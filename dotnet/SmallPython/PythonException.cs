using System;

namespace SmallPython;

/// <summary>
/// An engine exception, raised by engine code or by .NET.
/// </summary>
/// <remarks>
/// Exceptions cross between .NET and the engine by type name and message: one
/// that escapes into .NET is copied into a PythonException and cleared, and a
/// host function throwing one raises a new exception of the builtin class it
/// names, with its message. Any other exception a host function throws raises
/// RuntimeError with its message.
/// </remarks>
public class PythonException : Exception
{
    /// <summary>An exception for a host function to throw: the engine raises the builtin class type with message.</summary>
    public PythonException(string type, string message) : this(type, message, "", 0) { }

    internal PythonException(string type, string message, string filename, long line)
        : base(message.Length == 0 ? type : type + ": " + message)
    {
        Type = type;
        PythonMessage = message;
        Filename = filename;
        Line = line;
    }

    /// <summary>The class name, qualified by its module unless it is a builtin.</summary>
    public string Type { get; }

    /// <summary>The text CPython's traceback shows after the type.</summary>
    public string PythonMessage { get; }

    /// <summary>Where the engine raised it, or empty when it was not raised by the engine.</summary>
    public string Filename { get; }

    /// <summary>The line it was raised at, or 0.</summary>
    public long Line { get; }
}
