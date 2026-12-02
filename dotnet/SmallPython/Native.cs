using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;

namespace SmallPython;

/// <summary>
/// spy.h and spy-std.h, one declaration each, in the engine library the
/// package carries (libsmallpython.so, libsmallpython.dylib, smallpython.dll).
/// Contexts and values are pointers; strings are the engine's UTF-8 (Text).
/// </summary>
internal static unsafe partial class Native
{
    private const string Library = "smallpython";

    // The SPYType values the conversions read.
    public const int None = 0, Bool = 1, Int = 2, Float = 3, String = 4, List = 5, Tuple = 6, Dict = 7, Bytes = 27;

    static Native()
    {
        NativeLibrary.SetDllImportResolver(typeof(Native).Assembly, Resolve);
    }

    /// <summary>
    /// The engine library: the file the AppContext switch SmallPython.Library
    /// names, else the one the runtime finds (a RID-specific build, or a
    /// package's runtimes/ through the deps file), else runtimes/RID/native/
    /// beside the application, where a project reference copies it.
    /// </summary>
    private static nint Resolve(string name, Assembly assembly, DllImportSearchPath? path)
    {
        if (name != Library) return 0;
        if (AppContext.GetData("SmallPython.Library") is string file) return NativeLibrary.Load(file);
        if (NativeLibrary.TryLoad(name, assembly, path, out nint handle)) return handle;
        string os = OperatingSystem.IsWindows() ? "win" : OperatingSystem.IsMacOS() ? "osx" : "linux";
        string arch = RuntimeInformation.ProcessArchitecture.ToString().ToLowerInvariant();
        string lib = OperatingSystem.IsWindows() ? "smallpython.dll" : OperatingSystem.IsMacOS() ? "libsmallpython.dylib" : "libsmallpython.so";
        string beside = Path.Combine(AppContext.BaseDirectory, "runtimes", os + "-" + arch, "native", lib);
        return File.Exists(beside) ? NativeLibrary.Load(beside) : 0;
    }

    [LibraryImport(Library)] public static partial byte* spy_version();
    [LibraryImport(Library)] public static partial nint spy_context_new();
    [LibraryImport(Library)] public static partial void spy_context_free(nint c);
    [LibraryImport(Library)] public static partial void spy_set_opaque(nint c, nint opaque);
    [LibraryImport(Library)] public static partial nint spy_get_opaque(nint c);
    [LibraryImport(Library)] public static partial int spy_std_init(nint c);
    [LibraryImport(Library)] public static partial int spy_std_load_native(nint c, byte* name, byte* path);

    [LibraryImport(Library)] public static partial nint spy_eval(nint c, byte* source, byte* filename);
    [LibraryImport(Library)] public static partial int spy_exec(nint c, byte* source, byte* filename);
    [LibraryImport(Library)] public static partial void spy_set_optimize(nint c, int level);
    [LibraryImport(Library)] public static partial nint spy_get_global(nint c, byte* name);
    [LibraryImport(Library)] public static partial int spy_set_global(nint c, byte* name, nint v);

    [LibraryImport(Library)] public static partial nint spy_native(nint c, byte* name, nint f, nint data, nint release);
    [LibraryImport(Library)] public static partial nint spy_call_keywords(nint c, nint f, nuint argc, nint* argv, nint keywords);

    [LibraryImport(Library)] public static partial nint spy_retain(nint v);
    [LibraryImport(Library)] public static partial void spy_release(nint v);
    [LibraryImport(Library)] public static partial int spy_type(nint v);
    [LibraryImport(Library)] public static partial nint spy_none(nint c);
    [LibraryImport(Library)] public static partial nint spy_bool(nint c, int b);
    [LibraryImport(Library)] public static partial nint spy_int(nint c, long n);
    [LibraryImport(Library)] public static partial nint spy_float(nint c, double x);
    [LibraryImport(Library)] public static partial nint spy_string(nint c, byte* s, nuint n);
    [LibraryImport(Library)] public static partial nint spy_bytes(nint c, byte* b, nuint n);
    [LibraryImport(Library)] public static partial nint spy_list(nint c);
    [LibraryImport(Library)] public static partial nint spy_tuple(nint c, nuint n, nint* items);
    [LibraryImport(Library)] public static partial nint spy_dict(nint c);
    [LibraryImport(Library)] public static partial int spy_list_append(nint c, nint list, nint item);
    [LibraryImport(Library)] public static partial nint spy_get_item(nint c, nint v, nint key);
    [LibraryImport(Library)] public static partial int spy_set_item(nint c, nint v, nint key, nint item);
    [LibraryImport(Library)] public static partial nint spy_get_attr(nint c, nint v, byte* name);
    [LibraryImport(Library)] public static partial int spy_set_attr(nint c, nint v, byte* name, nint item);
    [LibraryImport(Library)] public static partial nint spy_iter(nint c, nint v);
    [LibraryImport(Library)] public static partial nint spy_next(nint c, nint v);
    [LibraryImport(Library)] public static partial int spy_as_int(nint c, nint v, long* n);
    [LibraryImport(Library)] public static partial int spy_as_float(nint c, nint v, double* x);
    [LibraryImport(Library)] public static partial byte* spy_as_string(nint c, nint v, nuint* n);
    [LibraryImport(Library)] public static partial byte* spy_as_bytes(nint c, nint v, nuint* n);
    [LibraryImport(Library)] public static partial int spy_truth(nint c, nint v);
    [LibraryImport(Library)] public static partial nint spy_repr(nint c, nint v);
    [LibraryImport(Library)] public static partial nint spy_str(nint c, nint v);

    [LibraryImport(Library)] public static partial byte* spy_error_type(nint c);
    [LibraryImport(Library)] public static partial byte* spy_error_filename(nint c);
    [LibraryImport(Library)] public static partial nuint spy_error_line(nint c);
    [LibraryImport(Library)] public static partial byte* spy_error_display(nint c);
    [LibraryImport(Library)] public static partial void spy_clear_error(nint c);
    [LibraryImport(Library)] public static partial nint spy_error(nint c, byte* type, byte* message);

    [LibraryImport(Library)] public static partial void spy_set_module_loader(nint c, nint loader, nint data);
    [LibraryImport(Library)] public static partial int spy_new_module(nint c, byte* name, nint init);
    [LibraryImport(Library)] public static partial int spy_exec_module(nint c, nint module, byte* source, byte* filename);
    [LibraryImport(Library)] public static partial void spy_set_output(nint c, nint write, nint flush, nint data);
    [LibraryImport(Library)] public static partial int spy_mount(nint c, byte* directory, byte* path, int flags);
    [LibraryImport(Library)] public static partial void spy_set_policy(nint c, nint policy, nint data);
    [LibraryImport(Library)] public static partial int spy_policy_check(nint c, byte* @event, nint args);

    [LibraryImport(Library)] public static partial int spy_set_limit(nint c, int limit, nuint value);
    [LibraryImport(Library)] public static partial nuint spy_get_limit(nint c, int limit);
    [LibraryImport(Library)] public static partial nuint spy_steps_used(nint c);
    [LibraryImport(Library)] public static partial nuint spy_collect(nint c);

    /// <summary>Whether an error is pending.</summary>
    public static bool ErrorPending(nint c) => *spy_error_type(c) != 0;

    /// <summary>The pending error as a PythonException, which clears it.</summary>
    public static PythonException TakeError(nint c)
    {
        string type = Text.Decode(spy_error_type(c));
        string file = Text.Decode(spy_error_filename(c));
        long line = (long)spy_error_line(c);
        string message = Text.Decode(spy_error_display(c));
        spy_clear_error(c);
        return new PythonException(type.Length > 0 ? type : "SystemError", message, file, line);
    }

    /// <summary>Sets an error of the builtin class type, unless one is pending.</summary>
    public static void Raise(nint c, string type, string message)
    {
        fixed (byte* t = Text.Encode(type), m = Text.Encode(message)) spy_error(c, t, m);
    }
}
