using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading;
using static SmallPython.Worker.Wire;

namespace SmallPython.Worker;

/// <summary>The steps the last operation spent and the bytes the engine holds.</summary>
public readonly record struct Usage(long Steps, long Memory);

/// <summary>
/// One Small Python engine in a spy-worker process of its own, which seals
/// itself under the operating system's sandbox before it runs any code and
/// speaks the worker protocol (docs/packaging/protocol.md) over its standard
/// input and output.
/// </summary>
/// <example><code>
/// using var py = Interpreter.Start(new() { Timeout = TimeSpan.FromSeconds(5) });
/// py.Define("greet", (rt, args, kwargs) => "hello " + args[0]);
/// object? v = py.Eval("greet('spy')"); // "hello spy"
/// </code></example>
/// <remarks>
/// Values cross by copy as .NET values: null (None), bool, long or
/// BigInteger (int), double, Complex, string, byte[] (bytes),
/// <see cref="PyByteArray"/>, <c>List&lt;object?&gt;</c> (list),
/// <see cref="PyTuple"/>, <see cref="PySet"/>, <see cref="PyFrozenSet"/>,
/// <see cref="PyDict"/>, and <see cref="PyObject"/> handles for anything
/// else. Sending also accepts the other integer types, float, char, arrays
/// and other lists, dictionaries in their enumeration order, and
/// <see cref="PyFunction"/>. A crash, a protocol violation, or a worker that
/// does not stop at its timeout loses the worker, and the interpreter with it
/// (<see cref="WorkerException"/>).
///
/// Operations are serialized on the interpreter. While a host function runs,
/// it may make nested requests through the interpreter it receives, but not
/// <see cref="Eval"/> or <see cref="Exec"/>.
/// </remarks>
public sealed class Interpreter : IDisposable
{
    /// <summary>The time past the timeout the worker has to stop an operation itself.</summary>
    private static readonly long Grace = Stopwatch.Frequency;
    private static readonly object End = new();
    private static readonly byte[] CloseMessage = Array.Empty<byte>();

    private readonly object sync = new();
    private readonly Process process;
    private readonly BlockingCollection<object> from = new(1);
    private readonly BlockingCollection<byte[]> to = new(2);
    private readonly CancellationTokenSource stop = new();
    // Handles the garbage collector found unreachable, released with the next message.
    private readonly ConcurrentQueue<long> released = new();
    private volatile bool ended;

    private readonly TimeSpan timeout;
    private readonly long limit;
    private readonly List<HostFunction> functions = new();
    private TextWriter? output;
    private Func<string, string?>? loader;
    private Action<string, PyTuple>? policy;

    private Exception? lost;
    private bool closed;
    private long deadline;
    private (long Token, Exception Error)? failure;
    private long tokens;
    private int depth;
    private int callbacks;

    /// <summary>The engine version the worker reported.</summary>
    public string Version { get; }

    /// <summary>The worker's process id.</summary>
    public int ProcessId { get; }

    /// <summary>Starts a worker, configured by options, and waits until it is ready.</summary>
    public static Interpreter Start(InterpreterOptions? options = null) => new(options ?? new InterpreterOptions());

    private Interpreter(InterpreterOptions o)
    {
        timeout = o.Timeout;
        limit = o.MessageLimit;
        output = o.Output ?? Console.Out;
        loader = o.Loader;
        policy = o.Policy;
        // protocol.md 9: an empty environment, working directory /, and only
        // descriptors 0 to 2, as the .NET runtime opens every other one
        // close-on-exec; the worker leaves the process group itself.
        var info = new ProcessStartInfo(o.Worker ?? WorkerExecutable.Path)
        {
            UseShellExecute = false,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            WorkingDirectory = Path.GetPathRoot(OperatingSystem.IsWindows() ? Environment.SystemDirectory : "/"),
        };
        info.Environment.Clear();
        try
        {
            process = Process.Start(info) ?? throw new WorkerException("cannot start the worker");
        }
        catch (Exception e) when (e is Win32Exception or IOException or UnauthorizedAccessException)
        {
            throw new WorkerException("cannot start the worker: " + e.Message);
        }
        ProcessId = process.Id;
        Daemon("spy-worker reader", () => Read(process.StandardOutput.BaseStream));
        Daemon("spy-worker writer", () => Write(process.StandardInput.BaseStream));
        var init = PyDict.Of(
            "std", o.Std,
            "step_limit", o.StepLimit,
            "memory_limit", o.MemoryLimit,
            "output_limit", o.OutputLimit,
            "policy", o.Policy != null,
            "timeout", o.Timeout.TotalSeconds,
            "message_limit", o.MessageLimit);
        try
        {
            Version = Run(INIT, init) as string ?? throw Violation("malformed version");
        }
        catch (Exception e)
        {
            lock (sync)
                Lose(e);
            throw;
        }
    }

    private static void Daemon(string name, ThreadStart task) => new Thread(task) { Name = name, IsBackground = true }.Start();

    /// <summary>Runs source and returns the value of its last expression statement, or null.</summary>
    public object? Eval(string source) => Run(EVAL, source, "<string>");

    /// <summary>Runs source for its effects.</summary>
    public void Exec(string source) => Run(EXEC, source, "<string>");

    /// <summary>Calls a global function by name with positional arguments.</summary>
    public object? Call(string function, params object?[] args) => CallKeywords(function, args, null);

    /// <summary>
    /// Calls function, a global name, a <see cref="PyObject"/> or a
    /// <see cref="PyFunction"/>, with positional and keyword arguments.
    /// </summary>
    public object? CallKeywords(object function, IEnumerable<object?> args, IReadOnlyDictionary<string, object?>? kwargs) =>
        Run(CALL, function, new PyTuple(args),
            new PyDict((kwargs ?? new Dictionary<string, object?>()).Select(kv => new KeyValuePair<object?, object?>(kv.Key, kv.Value))));

    /// <summary>Reads a global, falling back to builtins; NameError when there is none.</summary>
    public object? Get(string name) => Run(GET, name);

    /// <summary>Binds a global.</summary>
    public void Set(string name, object? value) => Run(SET, name, value);

    /// <summary>Deletes a global; KeyError when there is none.</summary>
    public void Delete(string name) => Run(DELETE, name);

    /// <summary>
    /// A host function as a value to pass into the engine, where it becomes a
    /// builtin function named name. The interpreter keeps f until it ends.
    /// </summary>
    public PyFunction Function(string name, HostFunction f)
    {
        lock (sync)
        {
            functions.Add(f);
            return new PyFunction(this, functions.Count, name);
        }
    }

    /// <summary>Binds <see cref="Function"/> as the global name.</summary>
    public void Define(string name, HostFunction f) => Set(name, Function(name, f));

    /// <summary>
    /// Makes <c>import name</c> create a module whose attributes are members,
    /// then run source in it; either may be null. Registering a name again
    /// replaces it.
    /// </summary>
    public void RegisterModule(string name, IReadOnlyDictionary<string, object?>? members, string? source) =>
        Run(MODULE, name,
            members == null ? null : new PyDict(members.Select(kv => new KeyValuePair<object?, object?>(kv.Key, kv.Value))),
            source);

    /// <summary>
    /// Lets the engine's <c>open()</c> reach a host directory at the absolute
    /// engine path path, or at its resolved host path when path is null.
    /// Mounts are fixed once the worker has run code.
    /// </summary>
    public void Mount(string directory, string? path, bool readOnly)
    {
        string resolved;
        try
        {
            resolved = RealPath(directory);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            throw new ArgumentException($"cannot mount '{directory}': {e.Message}", nameof(directory), e);
        }
        if (!Directory.Exists(resolved))
            throw new ArgumentException($"cannot mount '{directory}': not a directory", nameof(directory));
        Run(MOUNT, resolved, path ?? resolved, readOnly);
    }

    /// <summary>
    /// Opens the shared library at path, a native module built with
    /// spy-module.h, in the worker, so that <c>import name</c> runs its init
    /// there. The policy is asked first, with "dlopen" (name, path), path
    /// resolved as the worker receives it. Like <see cref="Mount"/>, it is
    /// refused once the worker has run code; the library's init and functions
    /// then run inside the sandbox.
    /// </summary>
    public void LoadNative(string name, string path)
    {
        string resolved = Path.GetFullPath(path);
        try
        {
            resolved = RealPath(resolved);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            // A missing library is the worker's ImportError, as for any other.
        }
        Run(NATIVE, name, resolved);
    }

    /// <summary>Runs the cycle collector and returns the number of values freed.</summary>
    public long Collect() => Result<long>(Run(COLLECT), "collect result");

    /// <summary>The steps the last operation spent and the bytes the engine holds now.</summary>
    public Usage GetUsage()
    {
        if (Run(USAGE) is PyTuple { Items: [long steps, long memory] })
            return new Usage(steps, memory);
        throw Violation("malformed usage result");
    }

    /// <summary>Whether the interpreter was closed or lost.</summary>
    public bool IsClosed
    {
        get
        {
            lock (sync)
                return closed || lost != null;
        }
    }

    /// <summary>
    /// Ends the worker: closes its input, waits a second for it to exit, and
    /// terminates it otherwise. Throws <see cref="InvalidOperationException"/>
    /// from a host function of this interpreter.
    /// </summary>
    public void Dispose()
    {
        lock (sync)
        {
            if (closed)
                return;
            if (callbacks > 0)
                throw new InvalidOperationException("cannot close the interpreter while a host function of it is running");
            closed = true;
            if (lost != null)
                return;
            to.TryAdd(CloseMessage);
            try
            {
                long until = Stopwatch.GetTimestamp() + Stopwatch.Frequency;
                while (from.TryTake(out var r, Remaining(until)) && r != End)
                {
                    // A message the closed worker still sent: ignored.
                }
            }
            catch (ThreadInterruptedException)
            {
                Thread.CurrentThread.Interrupt();
            }
            Finish();
        }
    }

    // Object operations (protocol.md 7.3), for PyObject.

    internal object? Op(int op, PyObject target, params object?[] operands)
    {
        var fields = new object?[operands.Length + 2];
        fields[0] = (long)op;
        fields[1] = target;
        operands.CopyTo(fields, 2);
        return Run(OP, fields);
    }

    internal T Result<T>(object? value, string what) => value is T t ? t : throw Violation("malformed " + what);

    internal IEnumerator<object?> Iterate(PyObject target)
    {
        var it = Result<PyObject>(Op(7, target), "iterator");
        while (true)
        {
            object? next;
            try
            {
                next = Op(8, it);
            }
            catch (PythonException e) when (e.Type == "StopIteration")
            {
                break;
            }
            yield return next;
        }
    }

    /// <summary>Queues a handle's release; the finalizer calls it on a thread of its own.</summary>
    internal void Drop(long id)
    {
        if (!ended)
            released.Enqueue(id);
    }

    // Requests (protocol.md 6).

    /// <summary>Makes one request, top-level or nested; the timeout spans the top level.</summary>
    private object? Run(byte kind, params object?[] fields)
    {
        lock (sync)
        {
            if (lost != null)
                throw lost;
            if (closed)
                throw new InvalidOperationException("the interpreter is closed");
            if ((kind == EVAL || kind == EXEC) && callbacks > 0)
                throw new InvalidOperationException("cannot evaluate source while a host function of this interpreter is running");
            bool top = depth == 0;
            if (top && timeout != TimeSpan.Zero)
                deadline = Stopwatch.GetTimestamp() + (long)(timeout.TotalSeconds * Stopwatch.Frequency) + Grace;
            depth++;
            try
            {
                Notice();
                byte[] data = Message(kind, this, fields);
                if (data.Length - 4 > limit)
                    throw new ArgumentException("message exceeds the limit");
                Send(data);
                byte[] reply = AwaitReply();
                object? value = DecodeOrLose(reply, 1)[0];
                if (reply[0] == RAISE)
                    throw EngineError(value);
                return value;
            }
            finally
            {
                depth--;
                if (top)
                    deadline = 0;
            }
        }
    }

    private byte[] AwaitReply()
    {
        while (true)
        {
            byte[] message = Receive();
            switch (message[0])
            {
                case RESULT or RAISE:
                    return message;
                case HOST or LOAD or OUTPUT or POLICY:
                    if (message[0] == POLICY && policy == null)
                        throw Violation("unexpected message kind 0x24");
                    Serve(message);
                    break;
                default:
                    throw Violation($"unexpected message kind 0x{message[0]:x2}");
            }
        }
    }

    /// <summary>
    /// Sends the notice of the handles released since the last one. It goes
    /// before the next message is encoded: a handle in that message stays
    /// reachable until then, so its release comes in a later notice.
    /// </summary>
    private void Notice()
    {
        var ids = new List<object?>();
        while (released.TryDequeue(out long id))
            ids.Add(id);
        if (ids.Count > 0)
            Send(Message(RELEASE, this, new PyTuple(ids)));
    }

    private static TimeSpan Remaining(long until) =>
        TimeSpan.FromSeconds(Math.Max(0, until - Stopwatch.GetTimestamp()) / (double)Stopwatch.Frequency);

    private void Send(byte[] data)
    {
        try
        {
            if (deadline == 0)
                to.Add(data);
            else if (!to.TryAdd(data, Remaining(deadline)))
                throw Lose(new OperationTimeoutException(timeout));
        }
        catch (ThreadInterruptedException)
        {
            Thread.CurrentThread.Interrupt();
            throw Lose(new WorkerException("interrupted while sending to the worker"));
        }
    }

    private byte[] Receive()
    {
        object? r;
        try
        {
            if (deadline == 0)
                r = from.Take();
            else if (!from.TryTake(out r, Remaining(deadline)))
                r = null;
        }
        catch (ThreadInterruptedException)
        {
            Thread.CurrentThread.Interrupt();
            throw Lose(new WorkerException("interrupted while waiting for the worker"));
        }
        return r switch
        {
            null => throw Lose(new OperationTimeoutException(timeout)),
            byte[] message => message,
            Wire.Violation v => throw Violation(v.Message),
            _ => throw Exited(),
        };
    }

    private object?[] DecodeOrLose(byte[] message, int n)
    {
        try
        {
            return Decode(message, this, n);
        }
        catch (Wire.Violation v)
        {
            throw Violation(v.Message);
        }
    }

    // Losing the worker (protocol.md 8).

    private Exception Violation(string what) => Lose(new WorkerException("the worker broke the protocol: " + what));

    private Exception Exited()
    {
        process.WaitForExit();
        int status = process.ExitCode;
        return Lose(new WorkerException("the worker ended with exit status " + status, status));
    }

    private Exception Lose(Exception e)
    {
        if (lost == null)
        {
            lost = e;
            Finish();
        }
        return lost;
    }

    private void Finish()
    {
        ended = true;
        released.Clear();
        while (to.TryTake(out _))
        {
        }
        to.TryAdd(CloseMessage);
        stop.Cancel();
        try
        {
            process.Kill();
        }
        catch (Exception e) when (e is InvalidOperationException or Win32Exception or NotSupportedException)
        {
            // It has exited.
        }
        process.WaitForExit();
        functions.Clear();
        failure = null;
        output = null;
        loader = null;
        policy = null;
    }

    /// <summary>The exception of a worker's RAISE.</summary>
    private Exception EngineError(object? raised)
    {
        var fields = new Dictionary<string, object?>();
        foreach (var item in (raised as PyDict)?.Items ?? Array.Empty<KeyValuePair<object?, object?>>())
        {
            if (item.Key is not string key || !fields.TryAdd(key, item.Value))
                throw Violation("malformed error");
        }
        if (fields.Count != 7
            || !fields.TryGetValue("type", out var t) || t is not string type
            || !fields.TryGetValue("message", out var m) || m is not string message
            || !fields.TryGetValue("filename", out var f) || f is not string filename
            || !fields.TryGetValue("line", out var l) || l is not long line
            || !fields.TryGetValue("exception", out var exception) || exception is not (null or PyObject)
            || !fields.TryGetValue("token", out var k) || k is not long token
            || !fields.TryGetValue("stop", out var s) || s is not string stopped)
            throw Violation("malformed error");
        var failed = failure;
        failure = null;
        if (stopped == "timeout")
            return new OperationTimeoutException(timeout);
        var cause = failed is { } x && x.Token == token ? x.Error : null;
        return new PythonException(type, message, filename, line, (PyObject?)exception, cause);
    }

    // Requests from the worker.

    private void Serve(byte[] request)
    {
        long started = Stopwatch.GetTimestamp();
        (object? Value, Exception? Failed) outcome;
        callbacks++;
        try
        {
            outcome = Dispatch(request);
        }
        finally
        {
            callbacks--;
            if (deadline != 0)
                deadline += Stopwatch.GetTimestamp() - started;
        }
        if (lost != null)
            throw lost;
        Notice();
        Exception? failed = outcome.Failed;
        byte[]? reply = null;
        if (failed == null)
        {
            try
            {
                reply = Message(RESULT, this, outcome.Value);
                if (reply.Length - 4 > limit)
                    failed = new ArgumentException("message exceeds the limit");
            }
            catch (Exception e) when (e is PythonException or ArgumentException)
            {
                failed = e;
            }
        }
        if (failed != null)
            reply = Message(RAISE, this, FailureOf(failed,
                request[0] == POLICY ? "PermissionError" : request[0] == OUTPUT ? "OSError" : "RuntimeError"));
        Send(reply!);
    }

    private static bool Fatal(Exception e) =>
        e is OutOfMemoryException or InsufficientExecutionStackException or ThreadInterruptedException;

    /// <summary>Serves a request: a protocol violation throws, a callback's failure is the outcome's.</summary>
    private (object? Value, Exception? Failed) Dispatch(byte[] request)
    {
        try
        {
            switch (request[0])
            {
                case HOST:
                {
                    var fields = DecodeOrLose(request, 3);
                    var kwargs = new Dictionary<string, object?>();
                    bool ok = fields[2] is PyDict;
                    foreach (var item in (fields[2] as PyDict)?.Items ?? Array.Empty<KeyValuePair<object?, object?>>())
                    {
                        if (item.Key is string key)
                            kwargs[key] = item.Value;
                        else
                            ok = false;
                    }
                    if (fields[0] is not long id || id < 1 || id > functions.Count || fields[1] is not PyTuple args || !ok)
                        throw Violation("malformed host call");
                    return (functions[(int)id - 1](this, args.Items, kwargs), null);
                }
                case LOAD:
                {
                    if (DecodeOrLose(request, 1)[0] is not string name)
                        throw Violation("malformed load");
                    return (loader?.Invoke(name), null);
                }
                case POLICY:
                {
                    var fields = DecodeOrLose(request, 2);
                    if (fields[0] is not string e || fields[1] is not PyTuple args)
                        throw Violation("malformed policy event");
                    policy!(e, args);
                    return (null, null);
                }
                default:
                {
                    if (DecodeOrLose(request, 1)[0] is not string text)
                        throw Violation("malformed output");
                    output!.Write(text);
                    return (null, null);
                }
            }
        }
        catch (Exception e) when (e is WorkerException or OperationTimeoutException && lost != null)
        {
            throw lost!;
        }
        catch (Exception e) when (Fatal(e))
        {
            // A fatal exception leaves the worker mid-turn: lose it, then go on unwinding.
            Lose(new WorkerException("a host function threw " + e.GetType().FullName + ": " + e.Message));
            throw;
        }
        catch (Exception e)
        {
            return (null, e);
        }
    }

    /// <summary>The failure (protocol.md 7.4) for what a callback threw.</summary>
    private PyDict FailureOf(Exception error, string otherwise)
    {
        long token = ++tokens;
        failure = (token, error);
        if (error is PythonException { Object: { } o } && o.Rt == this)
            return PyDict.Of("raise", o, "token", token);
        string type = otherwise;
        string message = error.Message;
        if (error is PythonException p)
        {
            type = p.Type;
            message = p.PythonMessage;
        }
        else if (error is ArgumentException or InvalidOperationException)
        {
            type = "ValueError";
        }
        return PyDict.Of("classes", PyTuple.Of(type), "args", null, "message", message, "token", token);
    }

    // The threads that move bytes, so the interpreter can wait for the
    // worker with a deadline.

    /// <summary>Reads frames, checking each length against the limit before allocating.</summary>
    private void Read(Stream input)
    {
        try
        {
            using (input)
            {
                var length = new byte[4];
                while (input.ReadAtLeast(length, 4, throwOnEndOfStream: false) == 4)
                {
                    long n = System.Buffers.Binary.BinaryPrimitives.ReadUInt32LittleEndian(length);
                    if (n < 1 || n > limit)
                    {
                        from.Add(new Wire.Violation("message length out of range"), stop.Token);
                        return;
                    }
                    var message = new byte[n];
                    if (input.ReadAtLeast(message, (int)n, throwOnEndOfStream: false) < n)
                        break;
                    from.Add(message, stop.Token);
                }
            }
            from.Add(End, stop.Token);
        }
        catch (OperationCanceledException)
        {
            // The interpreter ended.
        }
        catch (Exception e) when (e is IOException or ObjectDisposedException)
        {
            try
            {
                from.Add(End, stop.Token);
            }
            catch (OperationCanceledException)
            {
                // The interpreter ended.
            }
        }
    }

    /// <summary>Writes messages until CloseMessage, which closes the worker's input; after a failed write it discards them.</summary>
    private void Write(Stream output)
    {
        bool broken = false;
        try
        {
            using (output)
            {
                for (byte[] m; (m = to.Take()) != CloseMessage;)
                {
                    if (broken)
                        continue;
                    try
                    {
                        output.Write(m);
                        output.Flush();
                    }
                    catch (Exception e) when (e is IOException or ObjectDisposedException)
                    {
                        broken = true;
                    }
                }
            }
        }
        catch (Exception e) when (e is IOException or ObjectDisposedException or OperationCanceledException)
        {
            // The worker is gone; the reader reports it.
        }
    }

    /// <summary>path with every symbolic link resolved, as realpath does; IOException when it does not exist.</summary>
    private static string RealPath(string path)
    {
        string full = Path.GetFullPath(path);
        string root = Path.GetPathRoot(full)!;
        string current = root;
        foreach (string part in full[root.Length..].Split(
                     new[] { Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar }, StringSplitOptions.RemoveEmptyEntries))
        {
            string next = Path.Combine(current, part);
            FileSystemInfo info = Directory.Exists(next) ? new DirectoryInfo(next) : new FileInfo(next);
            if (!info.Exists)
                throw new IOException("no such file or directory");
            if (info.LinkTarget != null)
                next = RealPath(info.ResolveLinkTarget(returnFinalTarget: true)!.FullName);
            current = next;
        }
        return current;
    }
}
