using System.Collections;
using System.Collections.Generic;

namespace SmallPython.Worker;

/// <summary>The rich comparisons of <see cref="PyObject.Compare"/>, with their operation numbers (protocol.md 7.3).</summary>
public enum CompareOp
{
    /// <summary><c>&lt;</c></summary>
    Lt = 11,
    /// <summary><c>&lt;=</c></summary>
    Le = 12,
    /// <summary><c>==</c></summary>
    Eq = 13,
    /// <summary><c>!=</c></summary>
    Ne = 14,
    /// <summary><c>&gt;</c></summary>
    Gt = 15,
    /// <summary><c>&gt;=</c></summary>
    Ge = 16,
}

/// <summary>
/// A handle to an engine value the worker holds. Its methods do what Python
/// does, as requests to the worker. The worker releases the value with the
/// interpreter's next message after the garbage collector finds the handle
/// unreachable. Handles are equal only to themselves.
/// </summary>
public sealed class PyObject : IEnumerable<object?>
{
    internal readonly Interpreter Rt;
    internal readonly long Id;

    internal PyObject(Interpreter rt, long id)
    {
        Rt = rt;
        Id = id;
    }

    /// <summary>Queues the release; the finalizer thread never touches the worker.</summary>
    ~PyObject() => Rt.Drop(Id);

    /// <summary>The interpreter the value lives in.</summary>
    public Interpreter Interpreter => Rt;

    /// <summary><c>getattr(object, name)</c>.</summary>
    public object? GetAttr(string name) => Rt.Op(1, this, name);

    /// <summary><c>setattr(object, name, value)</c>.</summary>
    public void SetAttr(string name, object? value) => Rt.Op(2, this, name, value);

    /// <summary><c>object[key]</c>.</summary>
    public object? GetItem(object? key) => Rt.Op(3, this, key);

    /// <summary><c>object[key] = value</c>.</summary>
    public void SetItem(object? key, object? value) => Rt.Op(4, this, key, value);

    /// <summary><c>len(object)</c>.</summary>
    public long Len() => Rt.Result<long>(Rt.Op(5, this), "length");

    /// <summary><c>item in object</c>.</summary>
    public bool Contains(object? item) => Rt.Result<bool>(Rt.Op(6, this, item), "membership");

    /// <summary>Iterates the object as a for loop does, with <c>iter</c> and <c>next</c>.</summary>
    public IEnumerator<object?> GetEnumerator() => Rt.Iterate(this);

    IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();

    /// <summary><c>bool(object)</c>.</summary>
    public bool Truth() => Rt.Result<bool>(Rt.Op(9, this), "truth");

    /// <summary><c>hash(object)</c>.</summary>
    public long Hash() => Rt.Result<long>(Rt.Op(10, this), "hash");

    /// <summary><c>object &lt; other</c>, or another rich comparison; its result may be any value.</summary>
    public object? Compare(CompareOp op, object? other) => Rt.Op((int)op, this, other);

    /// <summary><c>repr(object)</c>.</summary>
    public string Repr() => Rt.Result<string>(Rt.Op(17, this), "repr");

    /// <summary><c>str(object)</c>.</summary>
    public string Str() => Rt.Result<string>(Rt.Op(18, this), "str");

    /// <summary><c>dir(object)</c>.</summary>
    public List<object?> Dir() => Rt.Result<List<object?>>(Rt.Op(19, this), "dir");

    /// <summary>Calls the object with positional arguments.</summary>
    public object? Call(params object?[] args) => Rt.CallKeywords(this, args, null);

    /// <summary>Calls the object with positional and keyword arguments.</summary>
    public object? CallKeywords(IEnumerable<object?> args, IReadOnlyDictionary<string, object?>? kwargs) =>
        Rt.CallKeywords(this, args, kwargs);

    /// <inheritdoc/>
    public override string ToString() => "PyObject(" + Id + ")";
}
