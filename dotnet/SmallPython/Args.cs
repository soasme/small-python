using System.Collections.Generic;

namespace SmallPython;

/// <summary>The arguments of a call to a host function.</summary>
public sealed class Args
{
    internal Args(IReadOnlyList<PyObject> positional, IReadOnlyDictionary<string, PyObject> keywords)
    {
        Positional = positional;
        Keywords = keywords;
    }

    /// <summary>The positional arguments.</summary>
    public IReadOnlyList<PyObject> Positional { get; }

    /// <summary>The keyword arguments, in the order of the call.</summary>
    public IReadOnlyDictionary<string, PyObject> Keywords { get; }

    /// <summary>The positional argument at index, decoded; TypeError when there are fewer.</summary>
    public T Get<T>(int index)
    {
        if (index >= Positional.Count)
            throw new PythonException("TypeError", "expected at least " + (index + 1) + " argument"
                + (index == 0 ? "" : "s") + ", got " + Positional.Count);
        return Positional[index].As<T>();
    }

    /// <summary>The keyword argument name, decoded, or otherwise when it was not given.</summary>
    public T Keyword<T>(string name, T otherwise) =>
        Keywords.TryGetValue(name, out PyObject? v) ? v.As<T>() : otherwise;
}
