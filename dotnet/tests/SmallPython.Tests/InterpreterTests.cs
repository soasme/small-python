using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Numerics;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Threading;
using Xunit;

namespace SmallPython.Tests;

public sealed class InterpreterTests : IDisposable
{
    private readonly Interpreter py = Interpreter.Create();

    public void Dispose() => py.Dispose();

    private T Eval<T>(string source) => py.Eval(source).As<T>();

    private static PythonException Raises(Action f) => Assert.Throws<PythonException>(f);

    private static PythonException Raises(Func<object?> f) => Assert.Throws<PythonException>(() => { f(); });

    [Fact]
    public void EvaluatesAndConverts()
    {
        Assert.Equal(42L, Eval<long>("6 * 7"));
        Assert.Equal(42, Eval<int>("6 * 7"));
        Assert.Equal(42UL, Eval<ulong>("6 * 7"));
        Assert.Equal(0.25, Eval<double>("1 / 4"));
        Assert.Equal(2.0, Eval<double>("2"));
        Assert.Equal(0.5f, Eval<float>("0.5"));
        Assert.Equal("spyspy", Eval<string>("'spy' * 2"));
        Assert.True(Eval<bool>("1 < 2"));
        Assert.Equal("ab"u8.ToArray(), Eval<byte[]>("b'ab'"));
        Assert.Equal("ab"u8.ToArray(), Eval<byte[]>("bytearray(b'ab')"));
        Assert.Equal(new byte[] { 1, 2 }, Eval<byte[]>("[1, 2]"));
        Assert.Equal("\udc80", Eval<string>("'\\udc80'"));
        Assert.Equal("\uD83D\uDE00", Eval<string>("'\\U0001F600'"));
        Assert.Equal(BigInteger.Parse("18446744073709551616"), Eval<BigInteger>("2 ** 64"));
        Assert.Equal(BigInteger.Parse("-18446744073709551616"), py.Eval("-2 ** 64").ToDotnet());
        Assert.Equal(ulong.MaxValue, Eval<ulong>("2 ** 64 - 1"));
        Assert.Equal(PyTuple.Of(1L, "a"), Eval<PyTuple>("(1, 'a')"));
        var natural = (List<object?>)py.Eval("[None, True, 1, 1.5, 's', (1,), {1: 'x'}, b'b']").ToDotnet()!;
        Assert.Equal(new object?[] { null, true, 1L, 1.5, "s", PyTuple.Of(1L) }, natural.Take(6));
        Assert.Equal(new Dictionary<object, object?> { [1L] = "x" }, natural[6]);
        Assert.Equal("b"u8.ToArray(), natural[7]);
        Assert.Equal(new List<long> { 0, 1, 4 }, Eval<List<long>>("(n * n for n in range(3))"));
        Assert.Equal(new long[] { 0, 1, 4 }, Eval<long[]>("(n * n for n in range(3))"));
        Assert.Equal(new[] { "a" }, Eval<IReadOnlyList<string>>("['a']"));
        Assert.Equal(new Dictionary<string, long> { ["a"] = 1 }, Eval<IDictionary<string, long>>("{'a': 1}"));
        Assert.True(py.Eval("None").IsNone);
        Assert.Null(Eval<long?>("None"));
        Assert.Equal(3L, Eval<long?>("3"));
        Assert.Null(Eval<string?>("None"));
        Assert.Equal("TypeError", Raises(() => Eval<long>("None")).Type);
        Assert.IsType<PyObject>(py.Eval("object()").ToDotnet());
        Assert.IsType<PyObject>(py.Eval("type('S', (str,), {})('x')").ToDotnet());
        Assert.Equal("TypeError", Raises(() => py.Eval("{None: 1}").ToDotnet()).Type);
    }

    [Fact]
    public void ReportsExceptions()
    {
        PythonException e = Raises(() => py.Exec("x = 1\nraise ValueError('bad')"));
        Assert.Equal("ValueError", e.Type);
        Assert.Equal("bad", e.PythonMessage);
        Assert.Equal("<string>", e.Filename);
        Assert.Equal(2, e.Line);
        Assert.Equal("ValueError: bad", e.Message);
        Assert.Equal(1L, Eval<long>("x"));
        Assert.Equal("TypeError", Raises(() => Eval<sbyte>("'a'")).Type);
        Assert.Equal("OverflowError", Raises(() => Eval<sbyte>("1000")).Type);
        Assert.Equal("OverflowError", Raises(() => Eval<byte>("-1")).Type);
        Assert.Equal("OverflowError", Raises(() => Eval<long>("2 ** 64")).Type);
        Assert.Equal("OverflowError", Raises(() => Eval<ulong>("2 ** 64")).Type);
        Assert.Equal("SyntaxError", Raises(() => py.Eval("1 +")).Type);
        Assert.Equal("SyntaxError", Raises(() => py.Eval("a\0")).Type);
        Assert.Equal("ValueError", Raises(() => py.Get("a\0")).Type);
        Assert.Equal("TypeError", Raises(() => Eval<bool>("1")).Type);
        Assert.Equal("NameError", Raises(() => py.Get("missing")).Type);
        Assert.Equal("TypeError", Raises(() => Eval<Thread>("1")).Type);
    }

    [Fact]
    public void GlobalsRoundTrip()
    {
        py.Set("items", new List<string> { "a", "b" });
        py.Set("pair", PyTuple.Of(1, 2.5));
        py.Set("big", new BigInteger(long.MinValue));
        py.Set("small", new object[] { (byte)1, (short)2, 3u, 4UL, 'c', 0.5f });
        Assert.Equal("a-b", Eval<string>("'-'.join(items)"));
        Assert.Equal(3.5, Eval<double>("pair[0] + pair[1]"));
        Assert.Equal("tuple", Eval<string>("type(pair).__name__"));
        Assert.True(Eval<bool>("big == -2 ** 63"));
        Assert.Equal("[1, 2, 3, 4, 'c', 0.5]", py.Get("small").Repr());
        Assert.Equal("OverflowError", Raises(() => py.Set("big", BigInteger.One << 63)).Type);
        Assert.Equal("OverflowError", Raises(() => py.Set("big", ulong.MaxValue)).Type);
        Assert.Equal("TypeError", Raises(() => py.Set("t", new Thread(() => { }))).Type);
        py.Get("items").GetAttr("append").Call("c");
        Assert.Equal(new List<string> { "a", "b", "c" }, py.Get("items").As<List<string>>());
        py.Set("s", "\udc80\uD83D\uDE00");
        Assert.True(Eval<bool>("s == '\\udc80\\U0001F600'"));
        Assert.Equal("\udc80\uD83D\uDE00", py.Get("s").As<string>());
    }

    [Fact]
    public void HostFunctions()
    {
        py.Define("add", (rt, args) => args.Get<long>(0) + args.Get<long>(1));
        py.Define("greet", (rt, args) => "hello " + args.Get<string>(0) + args.Keyword("end", "!"));
        py.Define("apply", (rt, args) => args.Positional[0].Call(args.Positional[1]));
        Assert.Equal(42L, Eval<long>("add(40, 2)"));
        Assert.Equal("hello spy!", Eval<string>("greet('spy')"));
        Assert.Equal("hello spy?", Eval<string>("greet('spy', end='?')"));
        Assert.Equal(42L, Eval<long>("apply(lambda n: n * 2, 21)"));
        Assert.Equal("TypeError: expected at least 2 arguments, got 1", Raises(() => py.Eval("add(1)")).Message);
        py.Exec("try:\n    add('a', 1)\nexcept TypeError as e:\n    caught = 'yes'");
        Assert.Equal("yes", Eval<string>("caught"));
        PyObject f = py.Function("twice", (rt, args) => args.Get<long>(0) * 2);
        Assert.Equal(10L, f.Call(5).As<long>());
        py.Set("inner", (HostFunction)((rt, args) => "inner"));
        Assert.Equal("inner", Eval<string>("inner()"));
    }

    [Fact]
    public void HostErrorsBecomeExceptions()
    {
        py.Define("fail", (rt, args) => throw new PythonException("KeyError", "missing"));
        py.Define("wrapped", (rt, args) => throw new IOException("disk on fire"));
        py.Define("misuse", (rt, args) => throw new InvalidOperationException("not now"));
        py.Exec("try:\n    fail()\nexcept KeyError:\n    ok = True");
        Assert.True(Eval<bool>("ok"));
        Assert.Equal("RuntimeError: disk on fire", Raises(() => py.Eval("wrapped()")).Message);
        Assert.Equal("RuntimeError: not now", Raises(() => py.Eval("misuse()")).Message);
        Assert.Equal(1L, Eval<long>("1"));
    }

    [Fact]
    public void OutputLoaderAndModules()
    {
        var printed = new StringWriter();
        py.SetOutput(printed);
        py.SetLoader(name => name == "greeting" ? "WORD = 'hi'\n" : null);
        py.RegisterModule("native", (rt, module) =>
        {
            module.SetAttr("answer", 42);
            rt.ExecModule(module, "double = answer * 2", "<native>");
        });
        py.Exec("import greeting, native\nprint(greeting.WORD, native.double, '\\udc80')");
        Assert.Equal("hi 84 \udc80\n", printed.ToString());
        Assert.Equal("ModuleNotFoundError", Raises(() => py.Exec("import nothing")).Type);
        py.RegisterModule("broken", (rt, module) => throw new IOException("cannot init"));
        Assert.Equal("RuntimeError: cannot init", Raises(() => py.Exec("import broken")).Message);
        py.SetLoader(name => throw new PythonException("ImportError", "the loader is broken"));
        Assert.Equal("ImportError: the loader is broken", Raises(() => py.Exec("import other")).Message);
        py.SetLoader(null);
        Assert.Equal("ModuleNotFoundError", Raises(() => py.Exec("import greeting2")).Type);
        py.SetOutput(new Failing());
        Assert.Equal("OSError", Raises(() => py.Exec("print(1)")).Type);
        py.SetOutput(null);
        Assert.Equal("OSError", Raises(() => py.Exec("print(1)")).Type);
    }

    private sealed class Failing : StringWriter
    {
        public override void Write(string? value) => throw new IOException("full");
    }

    [Fact]
    public void StdModulesAreOptional()
    {
        py.Exec("import sys");
        using (Interpreter bare = Interpreter.CreateBare())
            Assert.Equal("ModuleNotFoundError", Raises(() => bare.Exec("import sys")).Type);
        string version = typeof(Interpreter).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()!.InformationalVersion;
        Assert.Equal(version.Split('+')[0], Interpreter.Version);
    }

    [Fact]
    public void Limits()
    {
        py.SetLimit(Limit.Steps, 10_000);
        Assert.Equal("RuntimeError", Raises(() => py.Exec("while True: pass")).Type);
        long used = py.StepsUsed;
        Assert.True(used > 9_990 && used <= 10_000, "steps used " + used);
        Assert.Equal(2L, Eval<long>("1 + 1"));
        py.SetLimit(Limit.Steps, 0);
        var output = new StringWriter();
        py.SetOutput(output);
        py.SetLimit(Limit.Output, 4);
        Assert.Equal(4, py.GetLimit(Limit.Output));
        Assert.Equal("output limit exceeded", Raises(() => py.Exec("print('hello')")).PythonMessage);
        Assert.Equal("", output.ToString());
        Assert.Equal("ValueError", Raises(() => py.SetLimit(Limit.IntDigits, 100)).Type);
        Assert.Equal("ValueError", Raises(() => py.SetLimit(Limit.Memory, -1)).Type);
        py.SetOptimize(1);
        py.Exec("assert False");
    }

    [Fact]
    public void IterationAndItems()
    {
        Assert.Equal(new[] { 0L, 1, 4, 9 }, py.Eval("(n * n for n in range(4))").Select(v => v.As<long>()));
        PyObject d = py.Eval("{}");
        d.SetItem("k", new List<int> { 1, 2 });
        Assert.Equal("[1, 2]", d.GetItem("k").ToString());
        Assert.Equal("KeyError", Raises(() => d.GetItem("x")).Type);
        Assert.False(py.Eval("[]").Truth());
        Assert.Equal("ZeroDivisionError", Raises(() => py.Eval("[] if 1 // 0 else 1").Truth()).Type);
        PyObject failing = py.Eval("(1 // 0 for _ in range(1))");
        Assert.Equal("ZeroDivisionError", Raises(() => failing.GetEnumerator().MoveNext()).Type);
        PyObject f = py.Eval("lambda x, *, y=0: x + y");
        Assert.Equal(3L, f.CallKeywords(new object?[] { 1 }, new Dictionary<string, object?> { ["y"] = 2 }).As<long>());
        PyObject o = py.Eval("type('O', (), {})()");
        o.SetAttr("a", 1);
        Assert.Equal(1L, o.GetAttr("a").As<long>());
        Assert.Equal("AttributeError", Raises(() => o.GetAttr("b")).Type);
        Assert.StartsWith("<unprintable: ValueError: invalid literal", py.Eval("type('U', (), {'__str__': lambda s: int('no')})()").ToString());
    }

    public sealed record Doc(string? Title, List<string>? Tags, int? Rank, int Count, Dictionary<string, long>? Extra);

    public sealed record class Settable
    {
        public string? Name { get; init; }
        public long Size { get; set; }
    }

    public record struct Point(long X, long Y);

    [Fact]
    public void RecordsAndMaps()
    {
        var doc = new Doc("t", new List<string> { "a" }, null, 3, new Dictionary<string, long> { ["x"] = 1 });
        PyObject v = py.ToValue(doc);
        Assert.Equal("{'Title': 't', 'Tags': ['a'], 'Rank': None, 'Count': 3, 'Extra': {'x': 1}}", v.Repr());
        Doc back = v.As<Doc>();
        Assert.Equal(("t", 3, 1L), (back.Title, back.Count, back.Extra!["x"]));
        Assert.Equal(new[] { "a" }, back.Tags);
        Assert.Equal(new Doc("only", null, null, 0, null), Eval<Doc>("{'Title': 'only', 'unknown': 1}"));
        Assert.Equal(new Settable { Name = "n", Size = 2 }, Eval<Settable>("{'Name': 'n', 'Size': 2}"));
        Assert.Equal(new Point(1, 2), Eval<Point>("{'X': 1, 'Y': 2}"));
        Assert.Equal("{'X': 1, 'Y': 2}", py.ToValue(new Point(1, 2)).Repr());
        Assert.Equal("{1: 'a', 2: 'b', 3: 'c'}", py.ToValue(new SortedDictionary<int, string> { [3] = "c", [1] = "a", [2] = "b" }).Repr());
        Assert.Equal("TypeError", Raises(() => Eval<Doc>("{'Title': 1}")).Type);
    }

    [Fact]
    public void ValuesOfAnotherInterpreterAreRefused()
    {
        using Interpreter other = Interpreter.Create();
        PyObject v = other.Eval("[]");
        Assert.Equal("ValueError", Raises(() => py.Set("x", v)).Type);
    }

    [Fact]
    public void DisposedInterpreter()
    {
        Interpreter rt = Interpreter.Create();
        PyObject v = rt.Eval("[]");
        rt.Dispose();
        rt.Dispose();
        Assert.Throws<ObjectDisposedException>(() => rt.Eval("1"));
        Assert.Throws<ObjectDisposedException>(() => v.Repr());
        Assert.StartsWith("<unprintable: ", v.ToString());
    }

    [Fact]
    public void DisposingFromAHostFunctionIsRefused()
    {
        py.Define("shut", (rt, args) =>
        {
            rt.Dispose();
            return null;
        });
        Assert.Equal("RuntimeError", Raises(() => py.Exec("shut()")).Type);
        Assert.Equal(2L, Eval<long>("1 + 1"));
    }

    [Fact]
    public void AValueOutlivesTheCallsOfItsOwnMethods()
    {
        // The lambda's PyObject is unreachable once Call has its pointer; churn
        // releases what the collector dropped while the call runs.
        py.Define("churn", (rt, args) =>
        {
            for (int i = 0; i < 10; i++)
            {
                GC.Collect();
                GC.WaitForPendingFinalizers();
                rt.Collect();
            }
            return null;
        });
        for (int i = 0; i < 5; i++)
            Assert.Equal(new List<long> { 0, 1, 2 }, py.Eval("lambda: (churn(), list(range(3)))[1]").Call().As<List<long>>());
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private void MakeBoxes()
    {
        for (int i = 0; i < 100; i++) py.Eval("Box()");
    }

    [Fact]
    public void ReleasedValuesAreFreed()
    {
        py.Exec("freed = []\nclass Box:\n    def __del__(self): freed.append(1)");
        MakeBoxes();
        for (int i = 0; i < 50 && Eval<long>("len(freed)") < 100; i++)
        {
            GC.Collect();
            GC.WaitForPendingFinalizers();
        }
        Assert.Equal(100L, Eval<long>("len(freed)"));
    }

    [Fact]
    public void Policy()
    {
        var events = new List<string>();
        py.SetPolicy((name, args) =>
        {
            events.Add(name + "/" + args.Count);
            if (name == "exec") throw new UnauthorizedAccessException("no exec here");
            if (name == "net.fetch") throw new PythonException("ConnectionRefusedError", "blocked host");
        });
        Assert.Equal("PermissionError: no exec here", Raises(() => py.Exec("exec('1')")).Message);
        Assert.Equal("ConnectionRefusedError", Raises(() => py.CheckPolicy("net.fetch", "https://example.com")).Type);
        py.CheckPolicy("storage.save");
        Assert.Equal(new[] { "exec/1", "net.fetch/1", "storage.save/0" }, events);
        py.SetPolicy(null);
        py.Exec("exec('1')");
    }

    /// <summary>The example native module the Makefile builds (make examples/fib.so).</summary>
    private static string Fib([CallerFilePath] string here = "")
    {
        string path = Path.GetFullPath(Path.Combine(Path.GetDirectoryName(here)!, "../../../examples/fib.so"));
        Assert.True(File.Exists(path), path + ": build it with make examples/fib.so");
        return path;
    }

    [Fact]
    public void LoadsNativeModules()
    {
        string path = Fib();
        var events = new List<string>();
        py.SetPolicy((name, args) =>
        {
            if (name != "dlopen") return;
            string module = args[0].As<string>();
            events.Add(module + " " + args[1].As<string>());
            if (module == "refused") throw new UnauthorizedAccessException("no native code");
        });
        py.LoadNative("fib", path);
        Assert.Equal(12586269025L, Eval<long>("__import__('fib').fib(50)"));
        Assert.Equal("ValueError: fib() argument must be in 0..92", Raises(() => py.Exec("import fib\nfib.fib(-1)")).Message);

        Assert.Equal("PermissionError: no native code", Raises(() => py.LoadNative("refused", path)).Message);
        Assert.Equal(new[] { "fib " + path, "refused " + path }, events);
        Assert.Equal("ModuleNotFoundError", Raises(() => py.Exec("import refused")).Type);

        Assert.Equal("ImportError", Raises(() => py.LoadNative("missing", path + ".missing")).Type);
        Assert.Equal("ImportError", Raises(() => py.LoadNative("source", Fib().Replace(".so", ".c"))).Type);
        Assert.Equal("ImportError: dynamic module does not define module export function (spy_init_other)",
            Raises(() => py.LoadNative("other", path)).Message);
        Assert.Equal("ValueError", Raises(() => py.LoadNative("fib\0", path)).Type);
        Assert.Equal("ModuleNotFoundError", Raises(() => py.Exec("import missing")).Type);
    }

    /// <summary>The library stays open and linked to this engine, so a second interpreter loads it again, with its own module.</summary>
    [Fact]
    public void LoadsNativeModulesInEveryInterpreter()
    {
        string path = Fib();
        py.LoadNative("fib", path);
        py.Exec("import fib\nfib.mark = 1");
        Interpreter other = Interpreter.Create();
        other.LoadNative("fib", path);
        Assert.False(other.Eval("hasattr(__import__('fib'), 'mark')").As<bool>());
        Assert.Equal(55L, other.Eval("__import__('fib').fib(10)").As<long>());
        other.Dispose();
        Assert.Throws<ObjectDisposedException>(() => other.LoadNative("fib", path));
    }

    [Fact]
    public void Mounts()
    {
        if (OperatingSystem.IsWindows()) return; // the engine has no file system support on Windows
        string dir = Directory.CreateTempSubdirectory("spy-").FullName;
        try
        {
            File.WriteAllText(Path.Combine(dir, "note.txt"), "from the host");
            py.Mount(dir, "/data", true);
            Assert.Equal("from the host", Eval<string>("open('/data/note.txt').read()"));
            Assert.Equal("OSError", Raises(() => py.Exec("open('/data/new.txt', 'w')")).Type);
            Assert.Equal("PermissionError", Raises(() => py.Exec("open('/etc/hosts')")).Type);
        }
        finally
        {
            Directory.Delete(dir, true);
        }
    }

    [Fact]
    public void ThreadsTakeTurns()
    {
        py.Define("bump", (rt, args) => rt.Eval("n + 1"));
        py.Exec("n = 0");
        var threads = Enumerable.Range(0, 4).Select(_ => new Thread(() =>
        {
            for (int i = 0; i < 250; i++) py.Exec("n = bump()");
        })).ToList();
        threads.ForEach(t => t.Start());
        threads.ForEach(t => t.Join());
        Assert.Equal(1000L, Eval<long>("n"));
    }
}
