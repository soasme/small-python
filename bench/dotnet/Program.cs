// What the NuGet packages cost a user (docs/benchmark.md): creating an
// interpreter, a host-call round trip, an eval round trip, and fib(25) in the
// engine. The packages alternate over eight rounds, and the median of each
// measure is reported.
using System.Diagnostics;

const string Fib = "(lambda f: f(f, 25))(lambda f, n: n if n < 2 else f(f, n - 1) + f(f, n - 2))";

static double Ms(Stopwatch w) => w.Elapsed.TotalMilliseconds;

static Dictionary<string, double> InProcess()
{
    var w = Stopwatch.StartNew();
    using var py = SmallPython.Interpreter.Create();
    double create = Ms(w);
    py.Define("f", (rt, args) => args.Get<long>(0) + 1);
    w.Restart();
    py.Exec("s = 0\nfor i in range(5000):\n    s = f(s)");
    double host = Ms(w) / 5;
    w.Restart();
    for (int i = 0; i < 2000; i++) py.Eval("1");
    double evals = Ms(w) / 2;
    w.Restart();
    if (py.Eval(Fib).As<long>() != 75025) throw new Exception("fib(25) is wrong");
    return new() { ["create (ms)"] = create, ["host call (µs)"] = host, ["eval (µs)"] = evals, ["fib(25) (ms)"] = Ms(w) };
}

static Dictionary<string, double> Worker()
{
    var w = Stopwatch.StartNew();
    using var py = SmallPython.Worker.Interpreter.Start();
    double create = Ms(w);
    py.Define("f", (rt, args, kwargs) => (long)args[0]! + 1);
    w.Restart();
    py.Exec("s = 0\nfor i in range(5000):\n    s = f(s)");
    double host = Ms(w) / 5;
    w.Restart();
    for (int i = 0; i < 2000; i++) py.Eval("1");
    double evals = Ms(w) / 2;
    w.Restart();
    if ((long)py.Eval(Fib)! != 75025) throw new Exception("fib(25) is wrong");
    return new() { ["create (ms)"] = create, ["host call (µs)"] = host, ["eval (µs)"] = evals, ["fib(25) (ms)"] = Ms(w) };
}

var measures = new Dictionary<string, Func<Dictionary<string, double>>> { ["SmallPython"] = InProcess, ["SmallPython.Worker"] = Worker };
var runs = measures.Keys.ToDictionary(k => k, _ => new List<Dictionary<string, double>>());
for (int warm = 0; warm < 3; warm++) foreach (var (name, measure) in measures) measure(); // warm up the JIT
for (int round = 0; round < 8; round++)
    foreach (var (name, measure) in measures) runs[name].Add(measure());
var medians = runs.ToDictionary(r => r.Key, r => r.Value[0].Keys.ToDictionary(k => k, k =>
{
    var xs = r.Value.Select(x => x[k]).Order().ToList();
    return (xs[3] + xs[4]) / 2;
}));
var version = $".NET {Environment.Version}, engine {SmallPython.Interpreter.Version}";
if (args.Contains("--json"))
{
    Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(new Dictionary<string, object> { ["version"] = version, ["medians"] = medians }));
    return;
}
Console.WriteLine(version);
foreach (var (name, values) in medians)
    foreach (var (key, value) in values)
        Console.WriteLine($"{name,-20} {key,-16} {value:F2}");
