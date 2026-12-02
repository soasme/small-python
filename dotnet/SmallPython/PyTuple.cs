using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;

namespace SmallPython;

/// <summary>A Python tuple's items; a tuple decodes to it, and it converts to a tuple. Equal by its items.</summary>
public sealed class PyTuple : IReadOnlyList<object?>, IEquatable<PyTuple>
{
    private readonly object?[] items;

    /// <summary>A tuple of items, copied.</summary>
    public PyTuple(IEnumerable<object?> items) => this.items = items.ToArray();

    /// <summary>A tuple of the arguments.</summary>
    public static PyTuple Of(params object?[] items) => new(items);

    /// <inheritdoc/>
    public object? this[int index] => items[index];

    /// <inheritdoc/>
    public int Count => items.Length;

    /// <inheritdoc/>
    public IEnumerator<object?> GetEnumerator() => ((IEnumerable<object?>)items).GetEnumerator();

    IEnumerator IEnumerable.GetEnumerator() => items.GetEnumerator();

    /// <inheritdoc/>
    public bool Equals(PyTuple? other) => other is not null && items.SequenceEqual(other.items);

    /// <inheritdoc/>
    public override bool Equals(object? obj) => Equals(obj as PyTuple);

    /// <inheritdoc/>
    public override int GetHashCode()
    {
        var h = new HashCode();
        foreach (object? item in items) h.Add(item);
        return h.ToHashCode();
    }

    /// <inheritdoc/>
    public override string ToString() => "(" + string.Join(", ", items) + (items.Length == 1 ? ",)" : ")");
}
