using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace SmallPython;

/// <summary>
/// One independent Small Python engine context, in this process.
/// </summary>
/// <example>
/// <code>
/// using var py = Interpreter.Create();
/// py.Define("add", (rt, args) => args.Get&lt;long&gt;(0) + args.Get&lt;long&gt;(1));
/// long n = py.Eval("add(40, 2)").As&lt;long&gt;(); // 42
/// </code>
/// </example>
/// <remarks>
/// The engine runs in the .NET process, so it is only as trustworthy as its C
/// code: use it for code you trust, and the SmallPython.Worker package for any
/// other. Operations on an interpreter and its values take turns on the
/// interpreter; a host function runs on the thread that called into the engine
/// and may call back into it. Disposing frees the context; later operations
/// throw <see cref="ObjectDisposedException"/>.
/// </remarks>
public sealed unsafe class Interpreter : IDisposable
{
    private nint ctx;
    private GCHandle self;
    private TextWriter? output = Console.Out;
    private ModuleLoader? loader;
    private Policy? policy;
    private readonly Dictionary<string, ModuleInit> modules = new();
    // The callbacks below that are running: the engine is running beneath them.
    private int callbacks;
    // Values the garbage collector found unreachable, released on the next operation.
    private readonly ConcurrentQueue<nint> released = new();

    private Interpreter(bool std)
    {
        ctx = Native.spy_context_new();
        if (ctx == 0) throw new PythonException("MemoryError", "cannot create a context");
        self = GCHandle.Alloc(this, GCHandleType.Weak);
        Native.spy_set_opaque(ctx, GCHandle.ToIntPtr(self));
        Native.spy_set_output(ctx, (nint)(delegate* unmanaged[Cdecl]<nint, nint, byte*, nuint, int>)&Write, 0, 0);
        if (std && Native.spy_std_init(ctx) != 0)
        {
            PythonException e = Native.TakeError(ctx);
            Dispose();
            throw e;
        }
    }

    /// <summary>An interpreter with the standard module sys.</summary>
    public static Interpreter Create() => new(true);

    /// <summary>An interpreter with only the language core and its builtins.</summary>
    public static Interpreter CreateBare() => new(false);

    /// <summary>The engine version.</summary>
    public static string Version => Text.Decode(Native.spy_version());

    /// <summary>
    /// Frees the context and every value in it. Disposing again does nothing.
    /// Disposing from a host function, module initializer, loader, output, or
    /// policy of this interpreter throws <see cref="InvalidOperationException"/>,
    /// as the engine is running beneath it.
    /// </summary>
    public void Dispose()
    {
        lock (this)
        {
            if (callbacks > 0)
                throw new InvalidOperationException("cannot dispose the interpreter while it runs a host function");
            if (ctx == 0) return;
            Native.spy_context_free(ctx);
            ctx = 0;
            self.Free();
            released.Clear();
        }
    }

    /// <summary>Runs source and returns the value of its last expression statement, or None.</summary>
    public PyObject Eval(string source)
    {
        lock (this)
        {
            fixed (byte* s = Source(source), f = Text.Encode("<string>"))
                return Wrap(Native.spy_eval(Enter(), s, f));
        }
    }

    /// <summary>Runs source for its effects.</summary>
    public void Exec(string source)
    {
        lock (this)
        {
            fixed (byte* s = Source(source), f = Text.Encode("<string>"))
                Check(Native.spy_exec(Enter(), s, f));
        }
    }

    /// <summary>Reads a global; NameError when there is none.</summary>
    public PyObject Get(string name)
    {
        lock (this)
        {
            fixed (byte* n = Name(name))
                return Wrap(Native.spy_get_global(Enter(), n));
        }
    }

    /// <summary>Converts value as <see cref="ToValue"/> does and binds it to a global.</summary>
    public void Set(string name, object? value)
    {
        lock (this)
        {
            nint v = Ref(value);
            try
            {
                fixed (byte* n = Name(name)) Check(Native.spy_set_global(ctx, n, v));
            }
            finally
            {
                Native.spy_release(v);
            }
        }
    }

    /// <summary>A builtin function named name that calls f; the engine keeps f while the function lives.</summary>
    public PyObject Function(string name, HostFunction f)
    {
        lock (this)
        {
            Enter();
            return Wrap(NewFunction(name, f));
        }
    }

    /// <summary>Binds <see cref="Function"/> as the global name.</summary>
    public void Define(string name, HostFunction f)
    {
        lock (this) Set(name, Function(name, f));
    }

    /// <summary>
    /// Makes <c>import name</c> create a module and call init to fill it.
    /// Registering a name again replaces init.
    /// </summary>
    public void RegisterModule(string name, ModuleInit init)
    {
        lock (this)
        {
            fixed (byte* n = Name(name))
            {
                nint c = Enter();
                modules[name] = init;
                Check(Native.spy_new_module(c, n, (nint)(delegate* unmanaged[Cdecl]<nint, nint, int>)&InitModule));
            }
        }
    }

    /// <summary>
    /// Opens the shared library at path, a native module built with
    /// spy-module.h, and registers it as name, so that <c>import name</c> runs
    /// its init. The policy is asked first, with "dlopen" (name, path). A
    /// library that fails to load is closed and raises ImportError; one that
    /// loads stays open for the life of the process. Its code runs outside the
    /// policy and the limits, with the process's rights.
    /// </summary>
    public void LoadNative(string name, string path)
    {
        lock (this)
        {
            fixed (byte* n = Name(name), p = Name(path))
                Check(Native.spy_std_load_native(Enter(), n, p));
        }
    }

    /// <summary>Runs source with module's namespace as its globals.</summary>
    public void ExecModule(PyObject module, string source, string filename)
    {
        lock (this)
        {
            nint m = Ref(module);
            try
            {
                fixed (byte* s = Source(source), f = Name(filename))
                    Check(Native.spy_exec_module(ctx, m, s, f));
            }
            finally
            {
                Native.spy_release(m);
            }
        }
    }

    /// <summary>Sends what engine code prints to output, <see cref="Console.Out"/> by default; with null, print raises OSError.</summary>
    public void SetOutput(TextWriter? output)
    {
        lock (this)
        {
            nint write = output is null ? 0 : (nint)(delegate* unmanaged[Cdecl]<nint, nint, byte*, nuint, int>)&Write;
            Native.spy_set_output(Enter(), write, 0, 0);
            this.output = output;
        }
    }

    /// <summary>
    /// Maps a module name to its source, or null when there is none. For
    /// <c>import pkg.mod</c> it is asked for pkg.mod.__init__ (a package), then
    /// pkg.mod, then pkg.mod.__namespace__ (a namespace package). With null,
    /// only registered modules import.
    /// </summary>
    public void SetLoader(ModuleLoader? loader)
    {
        lock (this)
        {
            nint load = loader is null ? 0 : (nint)(delegate* unmanaged[Cdecl]<nint, nint, byte*, nint>)&Load;
            Native.spy_set_module_loader(Enter(), load, 0);
            this.loader = loader;
        }
    }

    /// <summary>Lets open() reach directory at the absolute engine path path, or at its own resolved path when path is null.</summary>
    public void Mount(string directory, string? path, bool readOnly)
    {
        lock (this)
        {
            fixed (byte* d = Name(directory), p = path is null ? null : Name(path))
                Check(Native.spy_mount(Enter(), d, p, readOnly ? 1 : 0));
        }
    }

    /// <summary>
    /// Sets one limit. A spent step, memory or output limit stops the
    /// operation with RuntimeError (MemoryError for memory) that no handler
    /// catches; the next operation runs normally.
    /// </summary>
    public void SetLimit(Limit limit, long value)
    {
        lock (this)
        {
            if (value < 0) throw new PythonException("ValueError", "a limit cannot be negative");
            Check(Native.spy_set_limit(Enter(), (int)limit, (nuint)value));
        }
    }

    /// <summary>A limit's current value.</summary>
    public long GetLimit(Limit limit)
    {
        lock (this) return (long)Native.spy_get_limit(Enter(), (int)limit);
    }

    /// <summary>
    /// Asks policy before open (file, mode), a module's first import (name),
    /// exec, eval or compile of a string ("exec": source), input (prompt, if
    /// given), and <see cref="LoadNative"/> ("dlopen": name, path). With null,
    /// everything is allowed.
    /// </summary>
    public void SetPolicy(Policy? policy)
    {
        lock (this)
        {
            nint check = policy is null ? 0 : (nint)(delegate* unmanaged[Cdecl]<nint, nint, byte*, nint, int>)&CheckPolicy;
            Native.spy_set_policy(Enter(), check, 0);
            this.policy = policy;
        }
    }

    /// <summary>Asks the policy about an event of the host's own, such as a network request; throws when refused.</summary>
    public void CheckPolicy(string @event, params object?[] args)
    {
        lock (this)
        {
            nint tuple = Ref(new PyTuple(args));
            try
            {
                fixed (byte* e = Name(@event)) Check(Native.spy_policy_check(ctx, e, tuple));
            }
            finally
            {
                Native.spy_release(tuple);
            }
        }
    }

    /// <summary>The steps the running or last top-level operation spent; calls spend only while a step limit is set.</summary>
    public long StepsUsed
    {
        get
        {
            lock (this) return (long)Native.spy_steps_used(Enter());
        }
    }

    /// <summary>Sets the optimization level, as python -O (1) and -OO (2).</summary>
    public void SetOptimize(int level)
    {
        lock (this) Native.spy_set_optimize(Enter(), level);
    }

    /// <summary>Runs the cycle collector and returns the number of values freed.</summary>
    public long Collect()
    {
        lock (this) return (long)Native.spy_collect(Enter());
    }

    /// <summary>
    /// Converts a .NET value into an engine value: null to None; bool; the
    /// integer types and BigInteger within 64 bits to int; double and float to
    /// float; string and char to str; byte[] to bytes; <see cref="PyTuple"/> to
    /// tuple; other lists and arrays to list; dictionaries to dict, in their
    /// enumeration order; records to a dict of their properties; a
    /// <see cref="PyObject"/> of this interpreter to itself; and a
    /// <see cref="HostFunction"/> to a builtin function.
    /// </summary>
    public PyObject ToValue(object? x)
    {
        lock (this) return new PyObject(this, Ref(x));
    }

    // The engine's callbacks, on the thread that called into the engine. None
    // lets an exception reach C: a failure becomes the engine's exception.

    private static Interpreter Of(nint c) => (Interpreter)GCHandle.FromIntPtr(Native.spy_get_opaque(c)).Target!;

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static nint CallHost(nint c, nuint argc, nint* argv, nint keywords, nint data)
    {
        Interpreter py = Of(c);
        py.callbacks++;
        try
        {
            var positional = new PyObject[(int)argc];
            for (int i = 0; i < positional.Length; i++)
                positional[i] = new PyObject(py, Native.spy_retain(argv[i]));
            var named = new Dictionary<string, PyObject>();
            if (keywords != 0)
            {
                var dict = new PyObject(py, Native.spy_retain(keywords));
                foreach (PyObject key in dict) named[key.As<string>()] = dict.GetItem(key);
            }
            var f = (HostFunction)GCHandle.FromIntPtr(data).Target!;
            return py.Ref(f(py, new Args(positional, named)));
        }
        catch (Exception e)
        {
            py.Raise(e, "RuntimeError");
            return 0;
        }
        finally
        {
            py.callbacks--;
        }
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void ReleaseHost(nint data) => GCHandle.FromIntPtr(data).Free();

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static int InitModule(nint c, nint module)
    {
        Interpreter py = Of(c);
        py.callbacks++;
        try
        {
            var m = new PyObject(py, Native.spy_retain(module));
            string name = m.GetAttr("__name__").As<string>();
            if (!py.modules.TryGetValue(name, out ModuleInit? init))
                throw new PythonException("ImportError", "no module named '" + name + "'");
            init(py, m);
            return 0;
        }
        catch (Exception e)
        {
            py.Raise(e, "RuntimeError");
            return -1;
        }
        finally
        {
            py.callbacks--;
        }
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static int Write(nint c, nint data, byte* text, nuint n)
    {
        Interpreter py = Of(c);
        py.callbacks++;
        try
        {
            py.output!.Write(Text.Decode(text, n));
            return 0;
        }
        catch (Exception)
        {
            return -1;
        }
        finally
        {
            py.callbacks--;
        }
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static nint Load(nint c, nint data, byte* name)
    {
        Interpreter py = Of(c);
        py.callbacks++;
        try
        {
            string? source = py.loader!(Text.Decode(name));
            if (source is null) return 0;
            fixed (byte* s = Text.Encode(source, out int n)) return Native.spy_bytes(c, s, (nuint)n);
        }
        catch (Exception e)
        {
            py.Raise(e, "RuntimeError");
            return 0;
        }
        finally
        {
            py.callbacks--;
        }
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static int CheckPolicy(nint c, nint data, byte* @event, nint args)
    {
        Interpreter py = Of(c);
        py.callbacks++;
        try
        {
            var items = new List<PyObject>();
            foreach (PyObject item in new PyObject(py, Native.spy_retain(args))) items.Add(item);
            py.policy!(Text.Decode(@event), items);
            return 0;
        }
        catch (Exception e)
        {
            py.Raise(e, "PermissionError");
            return -1;
        }
        finally
        {
            py.callbacks--;
        }
    }

    /// <summary>Sets e as the engine's pending error: a PythonException keeps its type, any other has type.</summary>
    private void Raise(Exception e, string type)
    {
        if (e is PythonException p) Native.Raise(ctx, p.Type, p.PythonMessage);
        else Native.Raise(ctx, type, e.Message);
    }

    // Shared by PyObject and the conversions.

    /// <summary>The context, after releasing what the garbage collector dropped.</summary>
    internal nint Enter()
    {
        ObjectDisposedException.ThrowIf(ctx == 0, this);
        while (released.TryDequeue(out nint v)) Native.spy_release(v);
        return ctx;
    }

    /// <summary>Queues v's reference for release; a finalizer calls it on a thread of its own.</summary>
    internal void Drop(nint v)
    {
        if (ctx != 0) released.Enqueue(v);
    }

    /// <summary>A new builtin function value, owned, that calls f.</summary>
    internal nint NewFunction(string name, HostFunction f)
    {
        fixed (byte* n = Name(name))
        {
            nint data = GCHandle.ToIntPtr(GCHandle.Alloc(f));
            return Made(Native.spy_native(ctx, n, (nint)(delegate* unmanaged[Cdecl]<nint, nuint, nint*, nint, nint, nint>)&CallHost,
                data, (nint)(delegate* unmanaged[Cdecl]<nint, void>)&ReleaseHost));
        }
    }

    /// <summary>Made, as a PyObject.</summary>
    internal PyObject Wrap(nint v) => new(this, Made(v));

    /// <summary>An owned engine result, or the pending error thrown.</summary>
    internal nint Made(nint v) => v != 0 ? v : throw Native.TakeError(ctx);

    internal void Check(int status)
    {
        if (status != 0) throw Native.TakeError(ctx);
    }

    internal nint Ref(object? x)
    {
        Enter();
        return Convert.Ref(this, ctx, x);
    }

    internal nint Context => ctx;

    internal static byte[] Name(string name) =>
        name.Contains('\0') ? throw new PythonException("ValueError", "embedded null character") : Text.Encode(name);

    private static byte[] Source(string source) =>
        source.Contains('\0') ? throw new PythonException("SyntaxError", "source code string cannot contain null bytes") : Text.Encode(source);
}
