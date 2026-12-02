using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

namespace SmallPython.Worker;

/// <summary>
/// The spy-worker the package carries for this platform, written once to the
/// user's cache directory, executable by the user alone, and named by its
/// hash; it is used from there only while its bytes equal the package's.
/// NuGet does not keep the execute bit, so the copy is what runs.
/// </summary>
internal static class WorkerExecutable
{
    private static readonly object Sync = new();
    private static string? path;

    internal static string Path
    {
        get
        {
            lock (Sync)
                return path ??= Extract();
        }
    }

    private static bool Windows => OperatingSystem.IsWindows();

    /// <summary>The runtime identifier of the package's native directories.</summary>
    internal static string Rid
    {
        get
        {
            string os = OperatingSystem.IsWindows() ? "win" : OperatingSystem.IsMacOS() ? "osx" : OperatingSystem.IsLinux() ? "linux" : "unknown";
            string arch = RuntimeInformation.OSArchitecture switch
            {
                Architecture.X64 => "x64",
                Architecture.Arm64 => "arm64",
                var other => other.ToString().ToLowerInvariant(),
            };
            return os + "-" + arch;
        }
    }

    /// <summary>Where the build put the package's worker: beside the app (a RID-specific build) or under runtimes/.</summary>
    private static string? Carried()
    {
        string name = Windows ? "spy-worker.exe" : "spy-worker";
        string directory = AppContext.BaseDirectory;
        foreach (string candidate in new[]
        {
            System.IO.Path.Combine(directory, name),
            System.IO.Path.Combine(directory, "runtimes", Rid, "native", name),
        })
        {
            if (File.Exists(candidate))
                return candidate;
        }
        return null;
    }

    private static string Extract()
    {
        string carried = Carried() ?? throw new WorkerException(
            "SmallPython.Worker has no worker for " + Rid + "; build spy-worker and name it with InterpreterOptions.Worker");
        byte[] bytes = File.ReadAllBytes(carried);
        string directory = CacheDirectory();
        string file = System.IO.Path.Combine(directory,
            "spy-worker-" + Convert.ToHexString(SHA256.HashData(bytes), 0, 8).ToLowerInvariant() + (Windows ? ".exe" : ""));
        try
        {
            if (!File.Exists(file) || !File.ReadAllBytes(file).AsSpan().SequenceEqual(bytes))
            {
                Directory.CreateDirectory(directory);
                string temporary = System.IO.Path.Combine(directory, "spy-worker-" + Guid.NewGuid().ToString("N") + ".tmp");
                File.WriteAllBytes(temporary, bytes);
                if (!OperatingSystem.IsWindows())
                    File.SetUnixFileMode(temporary, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
                File.Move(temporary, file, overwrite: true);
            }
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            throw new WorkerException("cannot write the worker to " + file + ": " + e.Message);
        }
        return file;
    }

    /// <summary>The user's cache directory, with small-python appended.</summary>
    private static string CacheDirectory()
    {
        string home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        string? base_ = OperatingSystem.IsMacOS() ? System.IO.Path.Combine(home, "Library", "Caches")
            : Windows ? Environment.GetEnvironmentVariable("LOCALAPPDATA")
            : Environment.GetEnvironmentVariable("XDG_CACHE_HOME") is { Length: > 0 } xdg ? xdg
            : System.IO.Path.Combine(home, ".cache");
        if (string.IsNullOrEmpty(base_))
            base_ = System.IO.Path.GetTempPath();
        return System.IO.Path.Combine(base_, "small-python");
    }
}
