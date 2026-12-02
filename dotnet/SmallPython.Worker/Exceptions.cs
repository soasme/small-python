using System;

namespace SmallPython.Worker;

/// <summary>
/// An engine exception that escaped, or one a host function throws for the
/// engine to raise: the builtin class it names, or RuntimeError when there is
/// none. When an exception a host function threw escapes, its
/// <see cref="Exception.InnerException"/> is what the host function threw.
/// </summary>
public class PythonException : Exception
{
    /// <summary>The class name, qualified by its module unless it is a builtin.</summary>
    public string Type { get; }

    /// <summary>The text CPython's traceback shows after the type.</summary>
    public string PythonMessage { get; }

    /// <summary>Where the engine raised it, or empty.</summary>
    public string Filename { get; }

    /// <summary>The line it was raised at, or 0.</summary>
    public long Line { get; }

    /// <summary>The exception object in the worker, or null when it could not be sent or was not raised there.</summary>
    public PyObject? Object { get; }

    /// <summary>An exception for a host function to throw.</summary>
    public PythonException(string type, string message) : this(type, message, "", 0, null, null) { }

    internal PythonException(string type, string message, string filename, long line, PyObject? obj, Exception? cause)
        : base(message.Length == 0 ? type : type + ": " + message, cause)
    {
        Type = type;
        PythonMessage = message;
        Filename = filename;
        Line = line;
        Object = obj;
    }
}

/// <summary>
/// The worker was lost (protocol.md 8): it crashed, broke the protocol, did
/// not stop at its timeout, or a host function threw a fatal exception. Every
/// later operation of the interpreter throws the same exception.
/// </summary>
public class WorkerException : Exception
{
    /// <summary>The worker's exit status, when it exited on its own; on Unix 128 plus the signal that ended it.</summary>
    public int? ExitStatus { get; }

    internal WorkerException(string message, int? exitStatus = null) : base(message) => ExitStatus = exitStatus;
}

/// <summary>
/// An operation ran past the interpreter's timeout. The engine stopped it and
/// the interpreter stays open, unless the worker did not stop within the
/// grace period: then it is lost, and its later operations throw this again.
/// </summary>
public class OperationTimeoutException : TimeoutException
{
    internal OperationTimeoutException(TimeSpan timeout)
        : base($"the operation exceeded the timeout of {(long)timeout.TotalMilliseconds} ms") { }
}
