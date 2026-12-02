# Small Python for .NET

Run [Small Python](https://github.com/soasme/small-python), a small Python
3.15 engine written in C11, inside a .NET 8 or later process. Each
`Interpreter` is a separate engine with its own globals and modules. The code
it runs sees only what you hand it: builtins, the functions and modules you
define for it, and the directories you mount. It cannot reach your .NET
objects, files, network, or environment unless a function of yours does so for
it.

```sh
dotnet add package SmallPython          # or SmallPython.Worker, for untrusted code
```

```csharp
using SmallPython;

using var py = Interpreter.Create();             // CreateBare(): no sys
py.Exec("def area(w, h):\n    return w * h");
long n = py.Eval("area(3, 4)").As<long>();        // 12
py.Set("limit", 10);
PyObject limit = py.Get("limit");
```

The package carries the engine for Linux (x86-64, arm64), macOS (arm64,
x86-64), and Windows (x86-64); nothing needs to be installed.

The engine runs in your process: use this package for code you trust, such as
configuration, rules, and plugins you ship. For code you do not trust, such as
users' scripts or code written by a language model, use `SmallPython.Worker`,
which runs the same engine in a sandboxed process of its own.

## Values

A `PyObject` is a reference to an engine value; the garbage collector
releases it. Its methods do what Python does: `GetAttr`, `SetAttr`,
`GetItem`, `SetItem`, `Call`, `CallKeywords`, iteration (it is an
`IEnumerable<PyObject>`), `Truth`, `IsNone`, `Repr`, and `Str`.

```csharp
foreach (PyObject square in py.Eval("(n * n for n in range(4))"))
    Console.WriteLine(square.As<long>());
string upper = py.Eval("str.upper").Call("spy").As<string>(); // "SPY"
```

Anything you pass in converts with `py.ToValue`; `As<T>()` and `ToDotnet()`
convert out:

| .NET | Python |
|---|---|
| `null` | `None` (out: for a nullable or reference type) |
| `bool` | `bool` (out: only a `bool`) |
| `long`, `int`, `short`, `sbyte`, `ulong`, `uint`, `ushort`, `byte`, `BigInteger` | `int` (beyond 64 bits in, or the target's range out: `OverflowError`) |
| `double`, `float` | `float` (out: also an `int`) |
| `string`, `char` | `str` |
| `byte[]` | `bytes` (out: also `bytearray` and any iterable of bytes) |
| `PyTuple` | `tuple` |
| other lists and arrays | `list` (out into `List<T>`, `T[]`, `IReadOnlyList<T>`, ...: any iterable) |
| dictionaries | `dict`, in enumeration order (out into `Dictionary<K, V>`, ...: any mapping) |
| records | `dict` of the properties (out: any mapping) |
| `HostFunction` | a builtin function |

```csharp
record User(string Name, List<string> Roles);

py.Set("user", new User("ada", new() { "dev" }));
User u = py.Eval("user | {'Name': user['Name'].title()}").As<User>();
```

## Host functions, modules, output

```csharp
py.Define("greet", (rt, args) => "hello " + args.Get<string>(0) + args.Keyword("end", "!"));
py.RegisterModule("config", (rt, module) =>
{
    module.SetAttr("region", "eu");
    rt.ExecModule(module, "def describe(): return 'region ' + region", "<config>");
});
py.SetLoader(name => sources.GetValueOrDefault(name));   // null: no such module
py.SetOutput(writer);                                   // Console.Out by default
py.Mount("/srv/reports", "/data", readOnly: true);      // open() reaches only this
py.LoadNative("fib", "/opt/app/fib.so");                // import fib runs its init
```

A host function that throws `new PythonException("KeyError", "missing")`
raises `KeyError` in the engine; any other exception raises `RuntimeError`
with its message. `LoadNative` opens a library built with `spy-module.h`
after asking the policy about `"dlopen"`; its code runs with the process's
rights, outside every limit, so load only libraries you trust.

## Limits, policy, errors, threads

```csharp
py.SetLimit(Limit.Steps, 1_000_000);
py.SetLimit(Limit.Memory, 64 << 20);
py.SetPolicy((name, args) =>                    // "open", "import", "exec", "input", "dlopen"
{
    if (name == "open") throw new UnauthorizedAccessException("no files");
});
```

An engine exception arrives as `PythonException`, with `Type`,
`PythonMessage`, `Filename`, and `Line`. An interpreter and its values may be
used from any thread; operations take turns. A disposed interpreter throws
`ObjectDisposedException`.

The specification is
[docs/packaging/dotnet.md](https://github.com/soasme/small-python/blob/main/docs/packaging/dotnet.md).
