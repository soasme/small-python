# SmallPython.Worker

Run [Small Python](https://github.com/soasme/small-python), a small Python
3.15 engine written in C11, from .NET 8 or later, in a `spy-worker` process
of its own that seals itself under the operating system's sandbox before it
runs any code. Use it for code you do not trust: users' scripts, code
written by a language model. An engine crash fails the operation with
`WorkerException`; it never takes your process down.

```sh
dotnet add package SmallPython.Worker
```

```csharp
using SmallPython.Worker;

using var py = Interpreter.Start(new() { Timeout = TimeSpan.FromSeconds(5) });
py.Define("greet", (rt, args, kwargs) => "hello " + args[0]);
object? v = py.Eval("greet('spy')"); // "hello spy"
```

The package carries the worker for Linux (x86-64, arm64), macOS (arm64,
x86-64), and Windows (x86-64); nothing needs to be installed. For code you
trust, the `SmallPython` package runs the same engine in your process.

## Options

```csharp
var py = Interpreter.Start(new InterpreterOptions
{
    StepLimit = 1_000_000,                   // RuntimeError past it
    MemoryLimit = 64 << 20,                  // MemoryError past it
    OutputLimit = 1 << 20,                   // bytes one operation may print
    Timeout = TimeSpan.FromSeconds(5),       // OperationTimeoutException
    Output = Console.Out,                    // receives print()
    Loader = name => sources.GetValueOrDefault(name),  // null: no such module
    Policy = (e, args) => { },               // throw to refuse "open", "import", ...
});
```

## Values

Values cross by copy: `null`, `bool`, `long` or `BigInteger`, `double`,
`Complex`, `string`, `byte[]`, `PyByteArray`, `List<object?>`, `PyTuple`,
`PySet`, `PyFrozenSet`, and `PyDict`. Anything else stays in the worker as
a `PyObject` handle, whose methods (`GetAttr`, `GetItem`, `Len`,
`Contains`, enumeration, `Compare`, `Call`, ...) are requests to it.

```csharp
py.Exec("class Point:\n    def __init__(self, x): self.x = x");
var point = (PyObject)py.Eval("Point(3)")!;
long x = (long)point.GetAttr("x")!;          // 3
```

| Exception | Meaning |
|---|---|
| `PythonException` | An engine exception; `Object` is the exception in the worker, and `InnerException` what your host function threw, if that escaped. |
| `OperationTimeoutException` | The operation ran past the timeout; the interpreter stays usable. |
| `WorkerException` | The worker crashed or misbehaved; the interpreter is gone. |

A host function receives `(rt, args, kwargs)` and may call back into the
interpreter, except for `Eval` and `Exec`. The worker seals itself under
the OS sandbox before it runs code, so mount directories (`Mount`) and load
native modules (`LoadNative`) first.

The specification is [docs/packaging/dotnet.md](https://github.com/soasme/small-python/blob/main/docs/packaging/dotnet.md);
the worker protocol is [docs/packaging/protocol.md](https://github.com/soasme/small-python/blob/main/docs/packaging/protocol.md).
