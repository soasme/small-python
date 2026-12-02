using System;
using System.Collections;
using System.Collections.Generic;

namespace SmallPython;

/// <summary>
/// A reference to an engine value. The garbage collector releases it once it
/// is unreachable, on the interpreter's next operation; it never outlives the
/// interpreter's <see cref="Interpreter.Dispose"/>. Its methods do what Python
/// does.
/// </summary>
public sealed unsafe class PyObject : IEnumerable<PyObject>
{
    private readonly Interpreter py;
    internal readonly nint Ptr;

    internal PyObject(Interpreter py, nint ptr)
    {
        this.py = py;
        Ptr = ptr;
    }

    /// <summary>Queues the reference for release; the context is touched only by the interpreter's next operation.</summary>
    ~PyObject() => py.Drop(Ptr);

    /// <summary>
    /// f's result, on the interpreter. The engine borrows Ptr until f returns,
    /// and a host function it calls may release what the collector dropped, so
    /// this value stays reachable until then (tests/tla/SpyDotnet.tla).
    /// </summary>
    private T With<T>(Func<T> f)
    {
        lock (py)
        {
            try
            {
                return f();
            }
            finally
            {
                GC.KeepAlive(this);
            }
        }
    }

    /// <summary>The interpreter the value belongs to.</summary>
    public Interpreter Interpreter => py;

    /// <summary>Whether the value is None.</summary>
    public bool IsNone => With(() =>
    {
        py.Enter();
        return Native.spy_type(Ptr) == Native.None;
    });

    /// <summary>Python truth, as bool(value).</summary>
    public bool Truth() => With(() =>
    {
        int truth = Native.spy_truth(py.Enter(), Ptr);
        return truth >= 0 ? truth != 0 : throw Native.TakeError(py.Context);
    });

    /// <summary>
    /// The value decoded into T: bool, the integer types, BigInteger, double,
    /// float, string, byte[] (from bytes, bytearray, or any iterable of
    /// bytes), <see cref="PyTuple"/>, a list, array, or other collection
    /// interface (from any iterable), a dictionary (from any mapping), a record
    /// (from a mapping, by property name, ignoring unknown keys), PyObject, a
    /// nullable type (null from None), or object, which gives
    /// <see cref="ToDotnet"/>'s result.
    /// </summary>
    public T As<T>() => With(() =>
    {
        py.Enter();
        return (T)Convert.Decode(py, Ptr, typeof(T))!;
    });

    /// <summary>
    /// The value as the .NET value it naturally maps to: null, bool, long or
    /// BigInteger, double, string, byte[], a List&lt;object?&gt; for a list,
    /// <see cref="PyTuple"/>, and a Dictionary&lt;object, object?&gt; for a
    /// dict, with their items converted likewise; this value itself for
    /// anything else, including subclasses of those types.
    /// </summary>
    public object? ToDotnet() => As<object?>();

    /// <summary>getattr(value, name).</summary>
    public PyObject GetAttr(string name) => With(() =>
    {
        fixed (byte* n = Interpreter.Name(name)) return py.Wrap(Native.spy_get_attr(py.Enter(), Ptr, n));
    });

    /// <summary>setattr(value, name, item).</summary>
    public void SetAttr(string name, object? item) => With(() =>
    {
        nint i = py.Ref(item);
        try
        {
            fixed (byte* n = Interpreter.Name(name)) py.Check(Native.spy_set_attr(py.Context, Ptr, n, i));
        }
        finally
        {
            Native.spy_release(i);
        }
        return 0;
    });

    /// <summary>value[key].</summary>
    public PyObject GetItem(object? key) => With(() =>
    {
        nint k = py.Ref(key);
        try
        {
            return py.Wrap(Native.spy_get_item(py.Context, Ptr, k));
        }
        finally
        {
            Native.spy_release(k);
        }
    });

    /// <summary>value[key] = item.</summary>
    public void SetItem(object? key, object? item) => With(() =>
    {
        nint k = py.Ref(key);
        try
        {
            nint i = py.Ref(item);
            try
            {
                py.Check(Native.spy_set_item(py.Context, Ptr, k, i));
            }
            finally
            {
                Native.spy_release(i);
            }
        }
        finally
        {
            Native.spy_release(k);
        }
        return 0;
    });

    /// <summary>Calls the value with positional arguments.</summary>
    public PyObject Call(params object?[] args) => CallKeywords(args, new Dictionary<string, object?>());

    /// <summary>Calls the value with positional and keyword arguments.</summary>
    public PyObject CallKeywords(IReadOnlyList<object?> args, IReadOnlyDictionary<string, object?> kwargs) => With(() =>
    {
        var argv = new nint[args.Count];
        nint keywords = 0;
        try
        {
            for (int n = 0; n < argv.Length; n++) argv[n] = py.Ref(args[n]);
            if (kwargs.Count > 0)
            {
                var named = new Dictionary<object, object?>();
                foreach (KeyValuePair<string, object?> e in kwargs) named[e.Key] = e.Value;
                keywords = py.Ref(named);
            }
            fixed (nint* a = argv)
                return py.Wrap(Native.spy_call_keywords(py.Enter(), Ptr, (nuint)argv.Length, a, keywords));
        }
        finally
        {
            foreach (nint a in argv) Native.spy_release(a);
            Native.spy_release(keywords);
        }
    });

    /// <summary>Iterates the value as a for loop does; an exception ending the iteration is thrown from MoveNext.</summary>
    public IEnumerator<PyObject> GetEnumerator()
    {
        PyObject it = With(() => py.Wrap(Native.spy_iter(py.Enter(), Ptr)));
        while (true)
        {
            PyObject? item = it.With(() =>
            {
                nint next = Native.spy_next(py.Enter(), it.Ptr);
                if (next != 0) return new PyObject(py, next);
                if (Native.ErrorPending(py.Context)) throw Native.TakeError(py.Context);
                return null;
            });
            if (item is null) yield break;
            yield return item;
        }
    }

    IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();

    /// <summary>repr(value).</summary>
    public string Repr() => With(() => py.Wrap(Native.spy_repr(py.Enter(), Ptr)).As<string>());

    /// <summary>str(value).</summary>
    public string Str() => With(() => py.Wrap(Native.spy_str(py.Enter(), Ptr)).As<string>());

    /// <summary>str(value), or a placeholder naming why it cannot be had.</summary>
    public override string ToString()
    {
        try
        {
            return Str();
        }
        catch (Exception e) when (e is PythonException or ObjectDisposedException)
        {
            return "<unprintable: " + e.Message + ">";
        }
    }
}
