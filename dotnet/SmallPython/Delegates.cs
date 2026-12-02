using System.Collections.Generic;

namespace SmallPython;

/// <summary>
/// A function of the host, called by engine code. Its result converts as by
/// <see cref="Interpreter.ToValue"/>; what it throws raises an engine
/// exception (see <see cref="PythonException"/>).
/// </summary>
public delegate object? HostFunction(Interpreter py, Args args);

/// <summary>Fills a module registered with <see cref="Interpreter.RegisterModule"/> on its first import.</summary>
public delegate void ModuleInit(Interpreter py, PyObject module);

/// <summary>A module's source, or null when there is none (see <see cref="Interpreter.SetLoader"/>).</summary>
public delegate string? ModuleLoader(string name);

/// <summary>
/// Decides whether the engine may perform an event. Returning allows it;
/// throwing refuses it: a <see cref="PythonException"/> raises its type, any
/// other exception PermissionError with its message.
/// </summary>
public delegate void Policy(string @event, IReadOnlyList<PyObject> args);
