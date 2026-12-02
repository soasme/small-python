using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;

namespace SmallPython.Worker;

/// <summary>A Python tuple's items.</summary>
public sealed class PyTuple : IEquatable<PyTuple>
{
    /// <summary>The items, in order.</summary>
    public IReadOnlyList<object?> Items { get; }

    /// <summary>A tuple of a copy of items.</summary>
    public PyTuple(IEnumerable<object?> items) => Items = items.ToArray();

    /// <summary>A tuple of items.</summary>
    public static PyTuple Of(params object?[] items) => new(items);

    /// <inheritdoc/>
    public bool Equals(PyTuple? other) => other is not null && Values.SequenceEqual(Items, other.Items);
    /// <inheritdoc/>
    public override bool Equals(object? obj) => Equals(obj as PyTuple);
    /// <inheritdoc/>
    public override int GetHashCode() => Values.Hash(Items);
    /// <inheritdoc/>
    public override string ToString() => "PyTuple(" + string.Join(", ", Items.Select(Values.Show)) + ")";
}

/// <summary>A Python set's items, in the worker's order; kept as a sequence, so .NET never hashes them.</summary>
public sealed class PySet : IEquatable<PySet>
{
    /// <summary>The items, in the worker's order.</summary>
    public IReadOnlyList<object?> Items { get; }

    /// <summary>A set of a copy of items.</summary>
    public PySet(IEnumerable<object?> items) => Items = items.ToArray();

    /// <summary>A set of items.</summary>
    public static PySet Of(params object?[] items) => new(items);

    /// <inheritdoc/>
    public bool Equals(PySet? other) => other is not null && Values.SequenceEqual(Items, other.Items);
    /// <inheritdoc/>
    public override bool Equals(object? obj) => Equals(obj as PySet);
    /// <inheritdoc/>
    public override int GetHashCode() => Values.Hash(Items);
    /// <inheritdoc/>
    public override string ToString() => "PySet(" + string.Join(", ", Items.Select(Values.Show)) + ")";
}

/// <summary>A Python frozenset's items, in the worker's order; kept as a sequence, so .NET never hashes them.</summary>
public sealed class PyFrozenSet : IEquatable<PyFrozenSet>
{
    /// <summary>The items, in the worker's order.</summary>
    public IReadOnlyList<object?> Items { get; }

    /// <summary>A frozenset of a copy of items.</summary>
    public PyFrozenSet(IEnumerable<object?> items) => Items = items.ToArray();

    /// <summary>A frozenset of items.</summary>
    public static PyFrozenSet Of(params object?[] items) => new(items);

    /// <inheritdoc/>
    public bool Equals(PyFrozenSet? other) => other is not null && Values.SequenceEqual(Items, other.Items);
    /// <inheritdoc/>
    public override bool Equals(object? obj) => Equals(obj as PyFrozenSet);
    /// <inheritdoc/>
    public override int GetHashCode() => Values.Hash(Items);
    /// <inheritdoc/>
    public override string ToString() => "PyFrozenSet(" + string.Join(", ", Items.Select(Values.Show)) + ")";
}

/// <summary>A Python dict's items, in order; kept as a sequence, so .NET never hashes the keys.</summary>
public sealed class PyDict : IEquatable<PyDict>
{
    /// <summary>The items, in order.</summary>
    public IReadOnlyList<KeyValuePair<object?, object?>> Items { get; }

    /// <summary>A dict of a copy of items.</summary>
    public PyDict(IEnumerable<KeyValuePair<object?, object?>> items) => Items = items.ToArray();

    /// <summary>A dict of alternating keys and values.</summary>
    public static PyDict Of(params object?[] keysAndValues)
    {
        if (keysAndValues.Length % 2 != 0)
            throw new ArgumentException("a key without a value", nameof(keysAndValues));
        var items = new KeyValuePair<object?, object?>[keysAndValues.Length / 2];
        for (int i = 0; i < items.Length; i++)
            items[i] = new(keysAndValues[2 * i], keysAndValues[2 * i + 1]);
        return new PyDict(items);
    }

    /// <summary>The value of the last item whose key equals key in .NET, or null.</summary>
    public object? Get(object? key)
    {
        object? value = null;
        foreach (var item in Items)
            if (Values.Equal(item.Key, key))
                value = item.Value;
        return value;
    }

    /// <inheritdoc/>
    public bool Equals(PyDict? other) =>
        other is not null && Items.Count == other.Items.Count
        && Items.Zip(other.Items).All(p => Values.Equal(p.First.Key, p.Second.Key) && Values.Equal(p.First.Value, p.Second.Value));
    /// <inheritdoc/>
    public override bool Equals(object? obj) => Equals(obj as PyDict);
    /// <inheritdoc/>
    public override int GetHashCode() => Items.Count;
    /// <inheritdoc/>
    public override string ToString() =>
        "PyDict(" + string.Join(", ", Items.Select(i => Values.Show(i.Key) + ": " + Values.Show(i.Value))) + ")";
}

/// <summary>A Python bytearray's contents; a bytes is a <c>byte[]</c>.</summary>
public sealed class PyByteArray : IEquatable<PyByteArray>
{
    private readonly byte[] bytes;

    /// <summary>A bytearray of a copy of bytes.</summary>
    public PyByteArray(byte[] bytes) => this.bytes = (byte[])bytes.Clone();

    /// <summary>A copy of the contents.</summary>
    public byte[] ToArray() => (byte[])bytes.Clone();

    internal byte[] Contents => bytes;

    /// <inheritdoc/>
    public bool Equals(PyByteArray? other) => other is not null && bytes.AsSpan().SequenceEqual(other.bytes);
    /// <inheritdoc/>
    public override bool Equals(object? obj) => Equals(obj as PyByteArray);
    /// <inheritdoc/>
    public override int GetHashCode() => bytes.Length;
    /// <inheritdoc/>
    public override string ToString() => "PyByteArray(" + Convert.ToHexString(bytes) + ")";
}

/// <summary>A host function registered with an interpreter, as a value to pass into it.</summary>
public sealed class PyFunction
{
    internal readonly Interpreter Rt;
    internal readonly long Id;
    internal readonly string Name;

    internal PyFunction(Interpreter rt, long id, string name)
    {
        Rt = rt;
        Id = id;
        Name = name;
    }

    /// <inheritdoc/>
    public override string ToString() => "PyFunction(" + Name + ")";
}

/// <summary>Structural equality for the values the protocol carries.</summary>
internal static class Values
{
    internal static bool Equal(object? a, object? b) => (a, b) switch
    {
        (byte[] x, byte[] y) => x.AsSpan().SequenceEqual(y),
        (string, _) or (_, string) => Equals(a, b),
        (IList x, IList y) => SequenceEqual(x.Cast<object?>().ToList(), y.Cast<object?>().ToList()),
        _ => Equals(a, b),
    };

    internal static bool SequenceEqual(IReadOnlyList<object?> a, IReadOnlyList<object?> b) =>
        a.Count == b.Count && a.Zip(b).All(p => Equal(p.First, p.Second));

    internal static int Hash(IReadOnlyList<object?> items) => items.Count;

    internal static string Show(object? x) => x switch
    {
        null => "null",
        string s => "\"" + s + "\"",
        byte[] b => "byte[" + Convert.ToHexString(b) + "]",
        IList l => "[" + string.Join(", ", l.Cast<object?>().Select(Show)) + "]",
        _ => x.ToString() ?? "",
    };
}
