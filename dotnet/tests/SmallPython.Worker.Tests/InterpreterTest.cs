using System;
using System.Runtime.InteropServices;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Numerics;
using System.Runtime.CompilerServices;
using System.Threading;
using Xunit;

namespace SmallPython.Worker.Tests;

public sealed class InterpreterTest : IDisposable
{
    private readonly List<Interpreter> started = new();

    private Interpreter Start(InterpreterOptions? options = null)
    {
        var py = Interpreter.Start(options);
        started.Add(py);
        return py;
    }

    public void Dispose()
    {
        foreach (var py in started)
            py.Dispose();
    }

    private static PythonException Raises(Action a) => Assert.Throws<PythonException>(a);

    /// <summary>The repository's root, above the test's output directory.</summary>
    private static string Root
    {
        get
        {
            for (var d = new DirectoryInfo(AppContext.BaseDirectory); d != null; d = d.Parent)
                if (File.Exists(Path.Combine(d.FullName, "spy.h")))
                    return d.FullName;
            throw new InvalidOperationException("no spy.h above " + AppContext.BaseDirectory);
        }
    }

    private static string TempDirectory()
    {
        string dir = Path.Combine(Path.GetTempPath(), "spy-worker-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        return dir;
    }

    [Fact]
    public void EvaluatesAndConverts()
    {
        var py = Start();
        Assert.Equal(typeof(Interpreter).Assembly.GetName().Version!.ToString(3), py.Version);
        Assert.Equal(42L, py.Eval("6 * 7"));
        var two64 = BigInteger.One << 64;
        Assert.Equal(two64, py.Eval("2 ** 64"));
        Assert.Equal(long.MinValue, py.Eval("-2 ** 63"));
        Assert.Equal(new Complex(0.5, 1), py.Eval("1j + 0.5"));
        Assert.Equal("\udc80x\uD83D\uDE00", py.Eval("'\\udc80x\\U0001F600'"));
        var values = Assert.IsType<List<object?>>(py.Eval("[None, True, b'a', bytearray(b'b'), (1,), {1: 'x'}, {2}, frozenset()]"));
        Assert.Equal(new byte[] { (byte)'a' }, values[2]);
        Assert.Null(values[0]);
        Assert.Equal(true, values[1]);
        Assert.Equal(new object?[] { new PyByteArray(new[] { (byte)'b' }), PyTuple.Of(1L), PyDict.Of(1L, "x"), PySet.Of(2L), PyFrozenSet.Of() },
            values.Skip(3));
        py.Set("big", -two64);
        Assert.Equal(true, py.Eval("big == -2 ** 64"));
        py.Set("s", "\udc80");
        Assert.Equal(true, py.Eval("s == '\\udc80'"));
        var m = new Dictionary<string, object?> { ["b"] = ulong.MaxValue, ["a"] = new object[] { 1.5f, 'c' } };
        py.Set("m", m);
        Assert.Equal("{'b': 18446744073709551615, 'a': [1.5, 'c']}", py.Eval("repr(m)"));
        Assert.Equal("TypeError", Raises(() => py.Set("t", new Thread(() => { }))).Type);
        var deep = new List<object?>();
        deep.Add(deep);
        Assert.Equal("RecursionError", Raises(() => py.Set("d", deep)).Type);
    }

    [Fact]
    public void Globals()
    {
        var py = Start();
        py.Set("x", 1);
        Assert.Equal(1L, py.Get("x"));
        Assert.IsType<PyObject>(py.Get("len"));
        py.Delete("x");
        Assert.Equal("NameError", Raises(() => py.Get("x")).Type);
        Assert.Equal("KeyError", Raises(() => py.Delete("x")).Type);
    }

    [Fact]
    public void ExceptionsCarryTheirPlace()
    {
        var py = Start();
        var e = Raises(() => py.Exec("x = 1\nraise ValueError('bad')"));
        Assert.Equal("ValueError: bad", e.Message);
        Assert.Equal(2, e.Line);
        Assert.Equal("<string>", e.Filename);
        Assert.Equal("ValueError('bad')", e.Object!.Repr());
    }

    [Fact]
    public void HostFunctionsAndNestedRequests()
    {
        var py = Start();
        py.Define("add", (rt, args, kwargs) =>
            args is [long a, long b] ? a + b : throw new PythonException("TypeError", "add(a, b)"));
        // Recursion through the engine and back, several levels deep.
        py.Define("down", (rt, args, kwargs) =>
        {
            long n = (long)args[0]!;
            return n == 0 ? 0L : (long)rt.Call("step", n - 1)! + 1;
        });
        py.Exec("def step(n):\n    return down(n)");
        Assert.Equal(42L, py.Eval("add(40, 2)"));
        Assert.Equal(10L, py.Eval("down(10)"));
        Assert.Equal("TypeError: add(a, b)", Raises(() => py.Eval("add('a')")).Message);
        py.Define("named", (rt, args, kwargs) => string.Join(",", kwargs.Keys));
        Assert.Equal("key,other", py.Eval("named(key=1, other=2)"));
        py.Define("nested_eval", (rt, args, kwargs) => rt.Eval("1"));
        Assert.Equal("ValueError", Raises(() => py.Eval("nested_eval()")).Type);
        py.Define("shut", (rt, args, kwargs) =>
        {
            rt.Dispose();
            return null;
        });
        Assert.Equal("ValueError", Raises(() => py.Eval("shut()")).Type);
        var twice = py.Function("twice", (rt, args, kwargs) => (long)args[0]! * 2);
        Assert.Equal(84L, py.CallKeywords(twice, new object?[] { 42L }, null));
        var f = Assert.IsType<PyObject>(Assert.IsType<PyObject>(py.Eval("lambda f: f")).Call(twice));
        Assert.Equal("twice", f.GetAttr("__name__"));
    }

    [Fact]
    public void HostErrorsComeBackAsTheirCause()
    {
        var py = Start();
        var fire = new IOException("disk on fire");
        py.Define("fail", (rt, args, kwargs) => throw fire);
        var e = Raises(() => py.Eval("fail()"));
        Assert.Equal("RuntimeError", e.Type);
        Assert.Same(fire, e.InnerException);
        py.Exec("try:\n    fail()\nexcept RuntimeError as e:\n    caught = str(e)");
        Assert.Equal("disk on fire", py.Get("caught"));
        // An engine exception passing through a host function keeps its identity.
        py.Define("relay", (rt, args, kwargs) => rt.Call("boom"));
        py.Exec("class Boom(Exception): pass\ndef boom(): raise Boom(7)");
        py.Exec("try:\n    relay()\nexcept Boom as e:\n    got = e.args");
        Assert.Equal(PyTuple.Of(7L), py.Get("got"));
    }

    [Fact]
    public void Objects()
    {
        var py = Start();
        var d = Assert.IsType<PyObject>(py.Eval("type('D', (dict,), {})(a=1)"));
        Assert.Equal(1L, d.GetItem("a"));
        d.SetItem("b", 2);
        Assert.Equal(2, d.Len());
        Assert.True(d.Contains("b"));
        Assert.True(d.Truth());
        Assert.Equal("KeyError", Raises(() => d.GetItem("zz")).Type);
        Assert.Equal("{'a': 1, 'b': 2}", d.Repr());
        Assert.Equal("{'a': 1, 'b': 2}", d.Str());
        d.SetAttr("note", "hi");
        Assert.Equal("hi", d.GetAttr("note"));
        Assert.Equal(false, d.Compare(CompareOp.Eq, PyDict.Of()));
        Assert.Equal(true, d.Compare(CompareOp.Ne, PyDict.Of()));
        Assert.Contains("note", d.Dir());
        Assert.Equal("TypeError", Raises(() => d.Hash()).Type);
        Assert.Equal(new object?[] { "a", "b" }, d.ToList());
        var f = Assert.IsType<PyObject>(py.Eval("lambda x, *, y=0: x + y"));
        Assert.Equal(3L, f.CallKeywords(new object?[] { 1 }, new Dictionary<string, object?> { ["y"] = 2 }));
        Assert.Equal(1L, f.Call(1));
        var other = Start();
        Assert.Throws<ArgumentException>(() => other.Set("x", f));
        Assert.Same(py, f.Interpreter);
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void MakeBoxes(Interpreter py)
    {
        for (int i = 0; i < 100; i++)
            py.Eval("Box()");
    }

    [Fact]
    public void ReleasedHandlesAreFreed()
    {
        var py = Start();
        py.Exec("freed = []\nclass Box:\n    def __del__(self): freed.append(1)");
        MakeBoxes(py);
        for (int i = 0; i < 50 && !Equals(py.Eval("len(freed)"), 100L); i++)
        {
            GC.Collect();
            GC.WaitForPendingFinalizers();
            Thread.Sleep(10);
            py.Collect();
        }
        Assert.Equal(100L, py.Eval("len(freed)"));
    }

    [Fact]
    public void OutputAndLoader()
    {
        var printed = new StringWriter();
        var py = Start(new() { Output = printed, Loader = name => name == "hello" ? "WORD = 'hi'" : null });
        py.RegisterModule("native", new Dictionary<string, object?> { ["answer"] = 42 }, "double = answer * 2");
        py.Exec("import hello, native\nprint(hello.WORD, native.double)");
        Assert.Equal("hi 84\n", printed.ToString());
        Assert.Equal("ModuleNotFoundError", Raises(() => py.Exec("import nothing")).Type);
    }

    [Fact]
    public void Limits()
    {
        var py = Start(new() { StepLimit = 10_000, MemoryLimit = 16 << 20 });
        Assert.Equal("RuntimeError", Raises(() => py.Exec("while True: pass")).Type);
        var usage = py.GetUsage();
        Assert.True(usage.Steps > 9_990 && usage.Steps <= 10_000 && usage.Memory > 0, usage.ToString());
        Assert.Equal("MemoryError", Raises(() => py.Exec("x = 'a' * (64 << 20)")).Type);
        Assert.Equal(2L, py.Eval("1 + 1"));
        Assert.Throws<ArgumentOutOfRangeException>(() => new InterpreterOptions { StepLimit = -1 });
        Assert.Throws<ArgumentOutOfRangeException>(() => new InterpreterOptions { MessageLimit = 0 });
        Assert.Throws<ArgumentOutOfRangeException>(() => new InterpreterOptions { Timeout = TimeSpan.FromSeconds(-1) });
        // The INIT message itself is over a limit this small.
        Assert.Throws<ArgumentException>(() => Start(new() { MessageLimit = 64 }));
        var small = Start(new() { MessageLimit = 1024 });
        Assert.Throws<ArgumentException>(() => small.Set("s", new string('x', 2000)));
        Assert.Equal(1L, small.Eval("1"));
        Assert.Equal("OverflowError", Raises(() => small.Eval("'x' * 2000")).Type);
        Assert.Equal(1L, small.Eval("1"));
    }

    [Fact]
    public void OutputLimit()
    {
        var printed = new StringWriter();
        var py = Start(new() { OutputLimit = 8, Output = printed });
        var e = Raises(() => py.Exec("print('1234')\ntry:\n    print('56789')\nexcept BaseException:\n    print('caught')"));
        Assert.Equal("RuntimeError: output limit exceeded", e.Message);
        Assert.Equal("1234\n", printed.ToString());
        py.Exec("print('again')");
    }

    [Fact]
    public void Policy()
    {
        var events = new List<string>();
        var refused = new UnauthorizedAccessException("not that");
        var py = Start(new()
        {
            Loader = name => "",
            Policy = (e, args) =>
            {
                events.Add(e + "[" + string.Join(", ", args.Items) + "]");
                if (args.Items is ["refused"])
                    throw refused;
                if (e == "import")
                    throw new PythonException("TypeError", "no modules");
            },
        });
        Assert.Equal(42L, py.Eval("eval('6 * 7')"));
        var e = Raises(() => py.Exec("exec('refused')"));
        Assert.Equal("PermissionError: not that", e.Message);
        Assert.Same(refused, e.InnerException);
        Assert.Equal("TypeError", Raises(() => py.Exec("import m")).Type);
        Assert.Equal(new[] { "exec[6 * 7]", "exec[refused]", "import[m]" }, events);
    }

    [Fact]
    public void OutputFailureRaisesOSError()
    {
        var py = Start(new() { Output = new FailingWriter() });
        var e = Raises(() => py.Exec("print('x')"));
        Assert.Equal("OSError", e.Type);
    }

    private sealed class FailingWriter : StringWriter
    {
        public override void Write(string? value) => throw new IOException("closed");
    }

    [Fact]
    public void TimeoutStopsTheOperationButNotWhileTheHostRuns()
    {
        var py = Start(new() { Timeout = TimeSpan.FromMilliseconds(300) });
        py.Define("slow", (rt, args, kwargs) =>
        {
            Thread.Sleep(500);
            return null;
        });
        py.Eval("slow()");
        var clock = Stopwatch.StartNew();
        Assert.Throws<OperationTimeoutException>(() => py.Exec("while True: pass"));
        Assert.True(clock.Elapsed < TimeSpan.FromSeconds(5), "the timeout took too long");
        Assert.False(py.IsClosed);
        Assert.Equal(1L, py.Eval("1"));
    }

    [DllImport("libc", EntryPoint = "kill")]
    private static extern int Kill(int pid, int signal);

    [Fact]
    public void ACrashedWorkerIsLost()
    {
        if (OperatingSystem.IsWindows())
            return;
        foreach (int signal in new[] { 11, 6, 9 }) // SIGSEGV, SIGABRT, SIGKILL on Linux and macOS
        {
            var py = Start();
            int pid = py.ProcessId;
            py.Define("crash", (rt, args, kwargs) => Kill(pid, signal));
            var e = Assert.Throws<WorkerException>(() => py.Eval("crash() or [0 for _ in range(10**9)]"));
            Assert.Equal(128 + signal, e.ExitStatus);
            Assert.Same(e, Assert.Throws<WorkerException>(() => py.Eval("1")));
            Assert.True(py.IsClosed);
        }
    }

    [Fact]
    public void AFatalExceptionInAHostFunctionLosesTheWorker()
    {
        var py = Start();
        py.Define("boom", (rt, args, kwargs) => throw new InsufficientExecutionStackException("boom"));
        Assert.Throws<InsufficientExecutionStackException>(() => py.Eval("boom()"));
        Assert.Throws<WorkerException>(() => py.Eval("1"));
    }

    [Fact]
    public void CloseIsGraceful()
    {
        var py = Start();
        py.Dispose();
        py.Dispose();
        Assert.True(py.IsClosed);
        Assert.Throws<InvalidOperationException>(() => py.Eval("1"));
    }

    [Fact]
    public void AMissingWorkerFailsToStart()
    {
        string dir = TempDirectory();
        Assert.Throws<WorkerException>(() => Interpreter.Start(new() { Worker = Path.Combine(dir, "none") }));
    }

    [Fact]
    public void TheWorkerIsSandboxedOnceCodeRuns()
    {
        if (!OperatingSystem.IsMacOS())
            return;
        string dir = TempDirectory();
        var py = Start();
        py.Mount(dir, "/data", true);
        py.Eval("1");
        Assert.Equal("PermissionError", Raises(() => py.Mount(dir, "/more", true)).Type);
    }

    [Fact]
    public void MountedDirectoriesAreReadable()
    {
        if (OperatingSystem.IsWindows())
            return;
        string dir = TempDirectory();
        File.WriteAllText(Path.Combine(dir, "note.txt"), "hello");
        var py = Start();
        py.Mount(dir, "/data", true);
        Assert.Equal("hello", py.Eval("open('/data/note.txt').read()"));
        Assert.Equal("OSError", Raises(() => py.Exec("open('/data/new.txt', 'w')")).Type);
        Assert.Throws<ArgumentException>(() => py.Mount(Path.Combine(dir, "missing"), null, true));
    }

    /// <summary>The example native module the Makefile builds (make examples/fib.so).</summary>
    private static string Fib()
    {
        string path = Path.Combine(Root, "examples", "fib.so");
        Assert.True(File.Exists(path), path + ": build it with make examples/fib.so");
        return path;
    }

    [Fact]
    public void LoadsNativeModules()
    {
        string path = Fib();
        var events = new List<string>();
        var py = Start(new()
        {
            Policy = (e, args) =>
            {
                if (e != "dlopen")
                    return;
                events.Add("[" + string.Join(", ", args.Items) + "]");
                if (Equals(args.Items[0], "refused"))
                    throw new UnauthorizedAccessException("no native code");
            },
        });
        py.LoadNative("fib", path);
        Assert.Equal("PermissionError: no native code", Raises(() => py.LoadNative("refused", path)).Message);
        Assert.Equal(new[] { "[fib, " + path + "]", "[refused, " + path + "]" }, events);
        Assert.Equal(12586269025L, py.Eval("__import__('fib').fib(50)"));
        Assert.Equal("ValueError: fib() argument must be in 0..92", Raises(() => py.Exec("import fib\nfib.fib(-1)")).Message);
        Assert.Equal("ModuleNotFoundError", Raises(() => py.Exec("import refused")).Type);
    }

    [Fact]
    public void NativeModuleFailures()
    {
        string path = Fib();
        var py = Start();
        Assert.Equal("ImportError", Raises(() => py.LoadNative("missing", path + ".missing")).Type);
        Assert.Equal("ImportError", Raises(() => py.LoadNative("source", Path.Combine(Root, "spy.h"))).Type);
        Assert.Equal("ImportError: dynamic module does not define module export function (spy_init_other)",
            Raises(() => py.LoadNative("other", path)).Message);
        Assert.Equal("ValueError: embedded null character", Raises(() => py.LoadNative("fib\0", path)).Message);
        Assert.Equal("ModuleNotFoundError", Raises(() => py.Exec("import missing")).Type);
        Assert.Equal("PermissionError: cannot load a native module after code has run",
            Raises(() => py.LoadNative("fib", path)).Message);
    }

    /// <summary>A module whose init aborts takes its worker with it, and nothing else.</summary>
    [Fact]
    public void ACrashingNativeInitLosesOnlyItsWorker()
    {
        string dir = TempDirectory();
        string source = Path.Combine(dir, "crash.c"), library = Path.Combine(dir, "crash.so");
        File.WriteAllText(source, "#include <stdlib.h>\n#include \"spy-module.h\"\n"
            + "SPY_MODULE int spy_init_crash(SPYContext *c, SPYValue *m) { (void)c, (void)m; abort(); }\n");
        string compiler = Environment.GetEnvironmentVariable("CC") is { Length: > 0 } cc ? cc
            : OperatingSystem.IsWindows() ? "gcc" : "cc";
        var build = new ProcessStartInfo(compiler);
        foreach (string arg in new[] { "-shared", "-fPIC", "-DSPY_SHARED_MODULE", "-I", Root, source, "-o", library })
            build.ArgumentList.Add(arg);
        using (var p = Process.Start(build)!)
        {
            p.WaitForExit();
            Assert.Equal(0, p.ExitCode);
        }
        var py = Start();
        py.LoadNative("crash", library);
        Assert.Throws<WorkerException>(() => py.Exec("import crash"));
        Assert.Throws<WorkerException>(() => py.Eval("1"));
        Assert.Equal(42L, Start().Eval("6 * 7"));
    }

    [Fact]
    public void ObjectsIterateAndStopAtTheEnd()
    {
        var py = Start();
        var gen = Assert.IsType<PyObject>(py.Eval("(n * n for n in range(4))"));
        Assert.Equal(new object?[] { 0L, 1L, 4L, 9L }, gen.ToList());
        var failing = Assert.IsType<PyObject>(py.Eval("(1 // n for n in [1, 0])"));
        using var it = failing.GetEnumerator();
        Assert.True(it.MoveNext());
        Assert.Equal("ZeroDivisionError", Assert.Throws<PythonException>(() => it.MoveNext()).Type);
    }
}
