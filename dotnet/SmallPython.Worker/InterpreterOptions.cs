using System;
using System.IO;

namespace SmallPython.Worker;

/// <summary>A host function: the interpreter calling it and the call's arguments.</summary>
/// <remarks>
/// Through the interpreter it receives it may make nested requests, except
/// <see cref="Interpreter.Eval"/> and <see cref="Interpreter.Exec"/>. What it
/// throws raises an engine exception (see <see cref="PythonException"/>); an
/// <see cref="OutOfMemoryException"/>, <see cref="InsufficientExecutionStackException"/>
/// or <see cref="System.Threading.ThreadInterruptedException"/> loses the
/// worker and goes on unwinding.
/// </remarks>
public delegate object? HostFunction(Interpreter rt, System.Collections.Generic.IReadOnlyList<object?> args,
    System.Collections.Generic.IReadOnlyDictionary<string, object?> kwargs);

/// <summary>How <see cref="Interpreter.Start"/> configures an interpreter; the defaults are the zero values described.</summary>
public sealed class InterpreterOptions
{
    private long stepLimit, memoryLimit, outputLimit, messageLimit = 64 << 20;
    private TimeSpan timeout = TimeSpan.Zero;

    /// <summary>Whether to register the standard module sys; true by default.</summary>
    public bool Std { get; set; } = true;

    /// <summary>Bounds the steps of each top-level operation; 0, the default, is unlimited. Exceeding it raises RuntimeError.</summary>
    public long StepLimit { get => stepLimit; set => stepLimit = NonNegative(value); }

    /// <summary>Bounds the bytes the engine may hold; 0, the default, is unlimited. Exceeding it raises MemoryError.</summary>
    public long MemoryLimit { get => memoryLimit; set => memoryLimit = NonNegative(value); }

    /// <summary>Bounds the bytes each top-level operation may print; 0, the default, is unlimited.</summary>
    public long OutputLimit { get => outputLimit; set => outputLimit = NonNegative(value); }

    /// <summary>
    /// Bounds the time one operation may run in the worker, host functions
    /// excluded; zero, the default, is unlimited. Exceeding it throws
    /// <see cref="OperationTimeoutException"/>.
    /// </summary>
    public TimeSpan Timeout
    {
        get => timeout;
        set => timeout = value >= TimeSpan.Zero ? value
            : throw new ArgumentOutOfRangeException(nameof(value), "the timeout must not be negative");
    }

    /// <summary>The largest message in bytes, either direction, from 1 to 2^32-1; 64 MiB by default.</summary>
    public long MessageLimit
    {
        get => messageLimit;
        set => messageLimit = value is >= 1 and <= 0xffffffffL ? value
            : throw new ArgumentOutOfRangeException(nameof(value), "the message limit must be from 1 to 2^32-1");
    }

    /// <summary>Receives printed text; <see cref="Console.Out"/> when null, the default.</summary>
    public TextWriter? Output { get; set; }

    /// <summary>
    /// Maps a module name to its source, or null when there is none; by
    /// default there is none. For <c>import pkg.mod</c> it is asked for
    /// <c>pkg.mod.__init__</c> (a package), then <c>pkg.mod</c>; source for
    /// <c>pkg.mod.__namespace__</c> makes a namespace package. What it throws
    /// fails the import.
    /// </summary>
    public Func<string, string?>? Loader { get; set; }

    /// <summary>
    /// Asked before the engine opens a file ("open": file, mode), imports a
    /// module for the first time ("import": name), executes source text
    /// ("exec": source), reads input ("input": prompt, if given), or loads a
    /// native module ("dlopen": name, path). Returning allows the event;
    /// throwing refuses it: a <see cref="PythonException"/> raises its type,
    /// any other exception PermissionError with its message. By default every
    /// event is allowed.
    /// </summary>
    public Action<string, PyTuple>? Policy { get; set; }

    /// <summary>The spy-worker executable to run instead of the one the package carries.</summary>
    public string? Worker { get; set; }

    private static long NonNegative(long limit) =>
        limit >= 0 ? limit : throw new ArgumentOutOfRangeException(nameof(limit), "a limit must not be negative");
}
