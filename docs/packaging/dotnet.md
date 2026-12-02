# NuGet packages

Status: specification and implementation for the .NET projects in
`dotnet/`, published to nuget.org by the `nuget` job of
`.github/workflows/publish.yml`.

## 1 Goals

1. Embed Small Python in a .NET program with one package reference: no C
   library to install and no compiler at the user's end. The packages carry
   the native files for every supported platform.
2. Keep the engine plain C11 that knows nothing of .NET. The engine library
   compiles the same `spy.c` and `spy-std.c` the Makefile does, with no C
   glue: C# calls `spy.h` directly.
3. Offer the two ways in of the Rust crates (`rust.md`), the Go module
   (`go.md`), and the Java artifacts (`java.md`): the engine in the .NET
   process, for trusted code, and the engine in a worker process
   (`protocol.md`), for untrusted code.
4. Follow .NET's conventions: `IDisposable` with `using`, PascalCase,
   generic conversion (`As<T>()`), the garbage collector for references,
   and `ObjectDisposedException` after disposal.

Not goals: .NET Framework, `netstandard2.0`, Unity, Native AOT and trimming
(the conversions reflect over record types), or Mono on mobile platforms.

## 2 Packages

The version is the engine's. Both target `net8.0`, the oldest .NET with
long-term support, and run on every later .NET.

| Package | Namespace | Role |
|---|---|---|
| `SmallPython` | `SmallPython` | The engine in this process, through P/Invoke. |
| `SmallPython.Worker` | `SmallPython.Worker` | The parent side of the worker protocol, in pure C#. It runs the `spy-worker` executable the package carries. |

The packages share no code and depend on nothing, so a program takes one,
the other, or both. The entry point of both is `Interpreter`, as in the
Java artifacts: .NET has no `Runtime` class to hide, but one name for one
idea across the JVM and .NET bindings reads better than two. The Python
values the packages model are `PyObject`, `PyTuple`, `PyDict`, and so on.

### 2.1 Native files

A package carries its native files under `runtimes/<rid>/native/`, the
layout NuGet resolves by runtime identifier: `linux-x64`, `linux-arm64`,
`osx-arm64`, `osx-x64`, and `win-x64`.

| Package | File | Built from |
|---|---|---|
| `SmallPython` | `libspy.so`, `libspy.dylib`, `spy.dll` | `spy.c` and `spy-std.c`, compiled together into one shared library |
| `SmallPython.Worker` | `spy-worker`, `spy-worker.exe` | the Makefile's `spy-worker` |

The engine library is named `spy`, as `libspy.a` is, and not after the
package: Windows names files without case, so a `smallpython.dll` would be
the package's own assembly, `SmallPython.dll`, to the loader.

The .NET host loads the engine library from the package's `runtimes/`
directory through the application's dependency file, or from the
application directory after a RID-specific publish. A resolver also tries
`runtimes/<rid>/native/` beside the application, where a project
reference copies it, and the `AppContext` switch `SmallPython.Library`
names a library to load instead, for platforms the package lacks. The
worker is found the same way; §4.5 says how it becomes executable.

`make dotnet-native` builds the files of this platform into
`dotnet/*/runtimes/`, which git ignores; the publish workflow builds those
of every platform and packs them together (§6). The packages also carry
`LICENSE` and the licenses of the tables the engine includes in
`licenses/`.

## 3 `SmallPython`

```csharp
using var py = Interpreter.Create();
py.Define("add", (rt, args) => args.Get<long>(0) + args.Get<long>(1));
long n = py.Eval("add(40, 2)").As<long>(); // 42
```

### 3.1 Interpreter

`Interpreter` owns one `SPYContext`. `Create` registers the standard layer
(`spy_std_init`); `CreateBare` has only the core and its `builtins`. Both
send output to `Console.Out`.

| Member | C API |
|---|---|
| `Eval(source)`, `Exec(source)` | `spy_eval`, `spy_exec`, filename `<string>` |
| `Get(name)`, `Set(name, value)` | `spy_get_global`, `spy_set_global` |
| `Function(name, f)`, `Define(name, f)` | `spy_native` with a release callback, then `spy_set_global` |
| `RegisterModule(name, init)`, `ExecModule(module, source, filename)` | `spy_new_module`, `spy_exec_module` |
| `LoadNative(name, path)` | `spy_std_load_native` |
| `SetOutput(writer)`, `SetLoader(loader)` | `spy_set_output`, `spy_set_module_loader` |
| `Mount(directory, path, readOnly)` | `spy_mount`; a null `path` is `NULL` |
| `SetLimit(limit, n)`, `GetLimit(limit)` | `spy_set_limit`, `spy_get_limit` |
| `SetPolicy(policy)`, `CheckPolicy(event, args...)` | `spy_set_policy` (throwing refuses), `spy_policy_check` |
| `StepsUsed`, `SetOptimize(level)`, `Collect()` | `spy_steps_used`, `spy_set_optimize`, `spy_collect` |
| `ToValue(x)` | the conversions of §3.3 |
| `Version` (static) | `spy_version` |
| `Dispose()` | `spy_context_free` |

Every member of an interpreter and of its values locks the interpreter: a
context is never entered by two threads at once, and a host function,
which runs on the calling thread, may call back into it, as the lock is
reentrant. After `Dispose` every operation throws
`ObjectDisposedException`. `Dispose` itself throws
`InvalidOperationException` from a host function, module initializer,
loader, output, or policy of the interpreter, as the engine is running
beneath it.

`Native.cs` declares each C function once with `LibraryImport`, passing
contexts and values as pointers. The context's opaque pointer is a weak
`GCHandle` to the interpreter; the engine's callbacks are static
`UnmanagedCallersOnly` methods that find the interpreter through it and
call its host function, module initializer, output, loader, or policy. A
host function is a strong `GCHandle`, freed by `spy_native`'s release
callback. Strings cross as the engine's UTF-8, converted in C# with a lone
surrogate in its three-byte form (CPython's surrogatepass), so every .NET
string reaches the engine and comes back unchanged (§3.3).

### 3.2 Values

`PyObject` holds one reference to an engine value. Its finalizer queues
the reference when the object becomes unreachable, and the interpreter
releases the queue on the thread of its next operation: the context is
never touched by the finalizer thread. After `Dispose` the queue is
dropped, because `spy_context_free` frees every value itself.

A method of a `PyObject` passes its pointer to the engine, and a host
function the engine calls may release the queue; so every method keeps its
object reachable (`GC.KeepAlive`) until it returns, or a temporary such as
`py.Eval("f").Call(g)` could be released while it runs.
`tests/tla/SpyDotnet.tla` models these lifetimes.

Its members are `As<T>`, `ToDotnet`, `GetAttr`, `SetAttr`, `GetItem`,
`SetItem`, `Call`, `CallKeywords`, `GetEnumerator` (it is an
`IEnumerable<PyObject>`), `Truth`, `IsNone`, `Repr`, and `Str`; `ToString`
is `str(value)`, or a placeholder naming the exception that prevented it.
A value passed to another interpreter is refused with `ValueError`.

### 3.3 Conversion

`ToValue` converts in; `As<T>()` converts out.

| .NET | Engine |
|---|---|
| `null` | `None`; out: for a reference or nullable type |
| `bool` | `bool` (out: only a `bool`) |
| `long`, `int`, `short`, `sbyte`, `ulong`, `uint`, `ushort`, `byte`, `BigInteger` | `int`; beyond `int64` in, or the target's range out: `OverflowError`; out into `BigInteger`: any size |
| `double`, `float` | `float` (out: also an `int`) |
| `string`, `char` | `str` |
| `byte[]` | `bytes` (out: also `bytearray` and any iterable of bytes) |
| `PyTuple` | `tuple` (out: any iterable) |
| other `IList`s, arrays included | `list`; out into `List<T>`, `T[]`, `IList<T>`, `IReadOnlyList<T>`, `IEnumerable<T>`, and the like: any iterable |
| `IDictionary` | `dict` in the dictionary's enumeration order; out into `Dictionary<K, V>`, `IDictionary<K, V>`, `IReadOnlyDictionary<K, V>`: any mapping |
| records, class or struct | `dict` of the public properties; out: any mapping, ignoring unknown keys, missing properties their default |
| `PyObject` | itself |
| `HostFunction` | a builtin function |

A record's list and dictionary properties decode their elements by their
declared type arguments. A record decodes through its constructor with the
most parameters that all name properties, after which the remaining
settable properties are set. `ToDotnet()` gives `null`, `bool`, `long` (or
`BigInteger` beyond 64 bits), `double`, `string`, `byte[]`, a
`List<object?>` for a list, `PyTuple`, and a `Dictionary<object, object?>`
for a dict (a `None` key raises `TypeError`), and the `PyObject` itself for
anything else, including instances of subclasses of those types.
`PyTuple` is equal by its items, so a tuple can be a dictionary key. A
.NET string is UTF-16: a lone surrogate in a Python `str` is a lone
`char`, but two adjacent lone surrogates, which Python keeps as two code
points, form one supplementary character in .NET and come back as it.

A host function receives the interpreter and `Args`: the positional
arguments as an `IReadOnlyList<PyObject>` and the keyword arguments as an
`IReadOnlyDictionary<string, PyObject>`; `Get<T>(index)` decodes one,
raising `TypeError` when there are fewer, and `Keyword(name, otherwise)`
one keyword.

### 3.4 Errors

`PythonException` is an exception in either direction: `Type`,
`PythonMessage` (`spy_error_display`'s text), `Filename`, and `Line`;
`Message` is `Type: message`. An engine exception that escapes is copied
out and cleared. A `PythonException` thrown by a host function, module
init, loader, or policy raises its type and message (`spy_error`); any
other exception raises `RuntimeError`, or for a policy `PermissionError`,
with the exception's message. Nothing reaches C as a .NET exception; an
output write that throws fails the `print` with `OSError`. .NET cannot
catch a stack overflow, which ends the process. Source containing NUL
raises `SyntaxError`; a name containing NUL raises `ValueError`.

### 3.5 Trust

As `rust.md` §3.5: the engine runs in the process's address space. Use
`SmallPython` for code you trust; for anything else use
`SmallPython.Worker`. `LoadNative` trusts the library completely, as
`rust.md` §3.5 says.

## 4 `SmallPython.Worker`

The .NET counterpart of the Python package (`python.md`), on the same
worker and protocol (`protocol.md`).

```csharp
using var py = Interpreter.Start(new() { Timeout = TimeSpan.FromSeconds(5) });
py.Define("greet", (rt, args, kwargs) => "hello " + args[0]);
object? v = py.Eval("greet('spy')"); // "hello spy"
```

### 4.1 Interpreter

`Interpreter.Start(options)` takes an `InterpreterOptions` with `Std`,
`StepLimit`, `MemoryLimit`, `OutputLimit`, `Timeout`, `MessageLimit`,
`Output` (a `TextWriter`; `Console.Out` when null), `Loader`
(`Func<string, string?>`), `Policy` (`Action<string, PyTuple>`), and
`Worker`, with the defaults and meaning of the Python package's arguments
(`python.md` §3.1); a negative limit or timeout, or a message limit outside
1 to 2³²−1, throws `ArgumentOutOfRangeException` when set. `Start` starts
the worker as `protocol.md` §9 describes, with an empty environment and the
root directory as its working directory, and sends `INIT`. `Process` cannot
start a process in a group of its own; the worker leaves the parent's group
itself (`protocol.md` §9, step 1).

| Member | Message |
|---|---|
| `Eval(source)`, `Exec(source)` | `EVAL`, `EXEC` |
| `Call(name, args...)`, `CallKeywords(function, args, kwargs)` | `CALL`; `function` is a global name, a `PyObject`, or a `PyFunction` |
| `Get(name)`, `Set(name, value)`, `Delete(name)` | `GET`, `SET`, `DELETE` |
| `Function(name, f)`, `Define(name, f)` | none, then `SET` |
| `RegisterModule(name, members, source)` | `MODULE` |
| `Mount(directory, path, readOnly)` | `MOUNT`, after resolving `directory` and its links |
| `LoadNative(name, path)` | `NATIVE`, after resolving `path` |
| `Collect()`, `GetUsage()` | `COLLECT`, `USAGE`: steps and memory |
| `PyObject`'s `GetAttr`, `SetAttr`, `GetItem`, `SetItem`, `Len`, `Contains`, enumeration, `Truth`, `Hash`, `Compare`, `Repr`, `Str`, `Dir`, `Call`, `CallKeywords` | `OP` 1 to 19, `CALL`; enumeration ends at `StopIteration` |
| `Version`, `ProcessId`, `IsClosed`, `Dispose()` | the `INIT` reply, the process id, state, closing |

Operations take the interpreter's lock, which is reentrant, so a host
function, `(rt, args, kwargs) => result` on the calling thread, may make
nested requests through `rt`; `Eval`, `Exec`, and `Dispose` throw
`InvalidOperationException` there. `Dispose` closes the worker's input and
waits up to a second for it to exit.

### 4.2 Values

Values cross as .NET values, one per row of `protocol.md` §4: `null`,
`bool`, `long` or `BigInteger`, `double`, `Complex`, `string`, `byte[]`,
`PyByteArray`, `List<object?>` (list), `PyTuple`, `PySet`, `PyFrozenSet`,
`PyDict` (items in order), and `PyObject`. Sending also accepts the other
integer types, `float`, `char`, arrays and other `IList`s, `IDictionary`s
in their enumeration order, and `PyFunction`; any other type fails with
`TypeError`, and content nested deeper than 200 levels with
`RecursionError`, before sending. Sets and dicts are kept as sequences, so
the parent never hashes what the worker sends. Strings are as in §3.3: a
lone surrogate crosses in its three-byte form and comes back as a lone
`char`.

`PyObject` is a handle to an engine value. Its finalizer queues its id,
released with the next message (`RELEASE`); the notice is sent before that
message is encoded, so a handle the message carries is released only after
it. Handles are equal only to themselves. `tests/tla/SpyDotnetWorker.tla`
models the turns, handle releases, timeouts, fatal exceptions, and closing.

### 4.3 Errors

| Exception | Meaning |
|---|---|
| `PythonException` | An engine exception escaped: `Type`, `PythonMessage`, `Filename`, `Line`, `Object` (a `PyObject`), and `InnerException`. |
| `WorkerException` | The worker was lost (`protocol.md` §8); `ExitStatus` is its exit status when it exited on its own, on Unix 128 plus the signal that ended it. |
| `OperationTimeoutException` | A `TimeoutException`: the operation ran past the timeout; the interpreter stays open, unless the worker did not stop within the grace period and was terminated. |
| `InvalidOperationException`, `ArgumentException` | Misuse: a closed interpreter, a value of another interpreter, a message over the limit, `Eval` in a host function. |

What a host function throws becomes the failure of `protocol.md` §7.4: a
`PythonException` carrying an object of this interpreter re-raises it
unchanged; another `PythonException` raises its type name (the builtin
class, else `RuntimeError`); `InvalidOperationException` and
`ArgumentException` raise `ValueError`, and any other exception
`RuntimeError`, or for a policy `PermissionError` and for output `OSError`,
with its message. If that exception escapes, the resulting
`PythonException`'s `InnerException` is what the host function threw. An
`OutOfMemoryException`, `InsufficientExecutionStackException`, or
`ThreadInterruptedException` loses the worker and goes on unwinding. Once
lost, every request throws the same exception.

### 4.4 Timeouts

As `go.md` §4.5, with two background threads per interpreter: a reader
hands each frame over a bounded collection, checking its length against the
limit before allocating, and a writer drains a queue of two messages. The
interpreter waits with the deadline of the timeout plus a grace period of
one second, extended by the time spent in host functions, the loader, and
output.

### 4.5 Worker executable

NuGet does not keep the execute bit, so at first use the worker the
package carries (§2.1), found beside the application or under
`runtimes/<rid>/native/`, is copied to `small-python/spy-worker-<hash>` in
the user's cache directory through a temporary file renamed into place,
executable by its owner alone; an existing copy is used only while its
bytes equal the package's. `InterpreterOptions.Worker` names a worker to
run instead.

### 4.6 Security

As `rust.md` §4.6.

## 5 Building and testing

```sh
make test-dotnet      # dotnet test both test projects, after the one below
make dotnet-native    # this platform's engine library and worker, into dotnet/*/runtimes
```

The tests are xUnit ports of the Java artifacts' (`java.md` §5):
conversion in both directions, records and dictionaries, exceptions and
their lines, host functions with errors and keywords, modules, the loader
and output, limits, the policy, native modules, mounts (not on Windows,
where the engine has no file system support), threads taking turns, values
of another interpreter, disposed interpreters, disposing from a host
function, and values the garbage collector releases, including one whose
method is still running; for the worker, nested callbacks, causes, object
operations and handle release, a timeout that excludes host time, workers
killed by `SIGSEGV`, `SIGABRT`, and `SIGKILL`, a fatal exception or
`Dispose` in a host function, a worker that cannot start, and the sealed
sandbox on macOS. Both check that the engine's version
is the package's.

## 6 Publishing

Pushing a version tag `vX.Y.Z` runs the `dotnet-native` and `nuget` jobs
of `.github/workflows/publish.yml`. One job per platform runs `make
test-dotnet` on .NET 8 and uploads its `runtimes/` directories; Linux
builds the engine library in a `manylinux_2_28` container, so it needs
only glibc 2.28, and links the worker statically, as the release archives
do; Windows builds with the runner's MinGW-w64 GCC, linking statically. A
last job gathers every platform's files, checks that each is there, packs
both packages, and pushes them to nuget.org, skipping a version already
there.

The job publishes by trusted publishing: it runs in the `nuget`
environment with `id-token: write`, and `NuGet/login` exchanges the job's
OIDC token for a short-lived API key of the nuget.org account `soasme`,
whose trusted publishing policy names this repository, `publish.yml`, and
the `nuget` environment. No long-lived key is stored.

## 7 Alternatives considered

1. **A C glue library**, as the Java artifacts' `spy-jni.c`. P/Invoke calls
   C directly, and `UnmanagedCallersOnly` methods are C callbacks, so C#
   alone binds `spy.h`.
2. **`netstandard2.0`**, for .NET Framework and Unity. It lacks
   `LibraryImport` and `UnmanagedCallersOnly`, so every callback would be
   a delegate kept alive by hand; .NET 8 is the oldest supported .NET.
3. **One package with both ways in.** Every program would download the
   engine library and the worker for five platforms.
4. **`IDisposable` values.** Forgetting `Dispose` leaks and calling it
   early fails; the finalizer, with a queue drained on the interpreter's
   own thread, is safe either way, as in the Java artifacts.
