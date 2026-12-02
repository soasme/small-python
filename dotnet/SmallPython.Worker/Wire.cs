using System;
using System.Buffers.Binary;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Numerics;
using System.Text;

namespace SmallPython.Worker;

/// <summary>
/// Values and messages of the worker protocol (docs/packaging/protocol.md).
/// Encoding trusts the parent's values; decoding trusts nothing and throws a
/// <see cref="Violation"/> for any message that breaks the protocol.
/// </summary>
internal static class Wire
{
    internal const int MaxDepth = 200;

    internal const byte INIT = 0x01, EVAL = 0x02, EXEC = 0x03, CALL = 0x04, GET = 0x05, SET = 0x06, DELETE = 0x07,
        MODULE = 0x08, MOUNT = 0x09, COLLECT = 0x0a, OP = 0x0b, RELEASE = 0x0c, USAGE = 0x0d, NATIVE = 0x0e,
        HOST = 0x21, LOAD = 0x22, OUTPUT = 0x23, POLICY = 0x24, RESULT = 0x40, RAISE = 0x41;

    /// <summary>What the worker broke.</summary>
    internal sealed class Violation : Exception
    {
        internal Violation(string what) : base(what) { }
    }

    /// <summary>A framed message of kind with fields, whose objects and functions must belong to rt.</summary>
    internal static byte[] Message(byte kind, Interpreter rt, params object?[] fields)
    {
        var e = new Encoder(rt);
        e.Bytes.Write(stackalloc byte[4]);
        e.Bytes.WriteByte(kind);
        foreach (var field in fields)
            e.Value(field, 0);
        byte[] message = e.Bytes.ToArray();
        BinaryPrimitives.WriteUInt32LittleEndian(message, (uint)(message.Length - 4));
        return message;
    }

    private sealed class Encoder
    {
        internal readonly MemoryStream Bytes = new();
        private readonly Interpreter rt;

        internal Encoder(Interpreter rt) => this.rt = rt;

        private void U32(long n)
        {
            Span<byte> b = stackalloc byte[4];
            BinaryPrimitives.WriteUInt32LittleEndian(b, (uint)n);
            Bytes.Write(b);
        }

        private void U64(long n)
        {
            Span<byte> b = stackalloc byte[8];
            BinaryPrimitives.WriteInt64LittleEndian(b, n);
            Bytes.Write(b);
        }

        private void Field(char tag, byte[] data)
        {
            Bytes.WriteByte((byte)tag);
            U32(data.Length);
            Bytes.Write(data);
        }

        private void Items(char tag, IReadOnlyList<object?> items, int depth)
        {
            Bytes.WriteByte((byte)tag);
            U32(items.Count);
            foreach (var item in items)
                Value(item, depth + 1);
        }

        private void Pairs(IReadOnlyCollection<KeyValuePair<object?, object?>> items, int depth)
        {
            Bytes.WriteByte((byte)'d');
            U32(items.Count);
            foreach (var item in items)
            {
                Value(item.Key, depth + 1);
                Value(item.Value, depth + 1);
            }
        }

        private void Int(long n)
        {
            Bytes.WriteByte((byte)'i');
            U64(n);
        }

        private void Big(BigInteger n)
        {
            if (n >= long.MinValue && n <= long.MaxValue)
                Int((long)n);
            else
                Field('I', Encoding.ASCII.GetBytes((n.Sign < 0 ? "-0x" : "0x") + Hex(BigInteger.Abs(n))));
        }

        private static string Hex(BigInteger n)
        {
            // ToString("x") of a positive value may lead with a sign digit 0.
            return n.ToString("x", CultureInfo.InvariantCulture).TrimStart('0');
        }

        private void Double(double d)
        {
            Bytes.WriteByte((byte)'f');
            U64(BitConverter.DoubleToInt64Bits(d));
        }

        internal void Value(object? x, int depth)
        {
            if (depth > MaxDepth)
                throw new PythonException("RecursionError", "value is too deeply nested to convert");
            switch (x)
            {
                case null: Bytes.WriteByte((byte)'N'); break;
                case bool b: Bytes.WriteByte((byte)(b ? 'T' : 'F')); break;
                case long n: Int(n); break;
                case int n: Int(n); break;
                case short n: Int(n); break;
                case sbyte n: Int(n); break;
                case byte n: Int(n); break;
                case ushort n: Int(n); break;
                case uint n: Int(n); break;
                case ulong n: Big(n); break;
                case BigInteger n: Big(n); break;
                case double d: Double(d); break;
                case float f: Double(f); break;
                case Complex c:
                    Bytes.WriteByte((byte)'c');
                    U64(BitConverter.DoubleToInt64Bits(c.Real));
                    U64(BitConverter.DoubleToInt64Bits(c.Imaginary));
                    break;
                case string s: Field('s', Utf8(s)); break;
                case char ch: Field('s', Utf8(ch.ToString())); break;
                case byte[] b: Field('b', b); break;
                case PyByteArray b: Field('B', b.Contents); break;
                case PyTuple t: Items('t', t.Items, depth); break;
                case PySet s: Items('S', s.Items, depth); break;
                case PyFrozenSet s: Items('z', s.Items, depth); break;
                case PyDict d: Pairs(d.Items, depth); break;
                case IDictionary m:
                {
                    var items = new List<KeyValuePair<object?, object?>>(m.Count);
                    foreach (DictionaryEntry entry in m)
                        items.Add(new(entry.Key, entry.Value));
                    Pairs(items, depth);
                    break;
                }
                case IList l:
                {
                    var items = new List<object?>(l.Count);
                    foreach (var item in l)
                        items.Add(item);
                    Items('l', items, depth);
                    break;
                }
                case PyObject o:
                    if (o.Rt != rt)
                        throw new ArgumentException("the value belongs to another interpreter");
                    Bytes.WriteByte((byte)'h');
                    U64(o.Id);
                    break;
                case PyFunction f:
                    if (f.Rt != rt)
                        throw new ArgumentException("the value belongs to another interpreter");
                    Bytes.WriteByte((byte)'p');
                    U64(f.Id);
                    Value(f.Name, depth);
                    break;
                default:
                    throw new PythonException("TypeError", "cannot convert " + x.GetType().FullName + " to a Python value");
            }
        }
    }

    /// <summary>s in UTF-8, where a lone surrogate takes its three-byte form (surrogatepass).</summary>
    internal static byte[] Utf8(string s)
    {
        var o = new MemoryStream(s.Length);
        for (int i = 0; i < s.Length; i++)
        {
            int c = s[i];
            if (char.IsHighSurrogate(s[i]) && i + 1 < s.Length && char.IsLowSurrogate(s[i + 1]))
                c = char.ConvertToUtf32(s[i], s[++i]);
            if (c < 0x80)
                o.WriteByte((byte)c);
            else if (c < 0x800)
            {
                o.WriteByte((byte)(0xc0 | c >> 6));
                o.WriteByte((byte)(0x80 | (c & 0x3f)));
            }
            else if (c < 0x10000)
            {
                o.WriteByte((byte)(0xe0 | c >> 12));
                o.WriteByte((byte)(0x80 | (c >> 6 & 0x3f)));
                o.WriteByte((byte)(0x80 | (c & 0x3f)));
            }
            else
            {
                o.WriteByte((byte)(0xf0 | c >> 18));
                o.WriteByte((byte)(0x80 | (c >> 12 & 0x3f)));
                o.WriteByte((byte)(0x80 | (c >> 6 & 0x3f)));
                o.WriteByte((byte)(0x80 | (c & 0x3f)));
            }
        }
        return o.ToArray();
    }

    /// <summary>Decodes exactly n values of message, after its kind, which must use it up.</summary>
    internal static object?[] Decode(byte[] message, Interpreter rt, int n)
    {
        var d = new Decoder(message, rt);
        var values = new object?[n];
        for (int i = 0; i < n; i++)
            values[i] = d.Value(0);
        if (d.At != message.Length)
            throw new Violation("trailing bytes in message");
        return values;
    }

    private sealed class Decoder
    {
        private readonly byte[] data;
        private readonly Interpreter rt;
        internal int At = 1;

        internal Decoder(byte[] data, Interpreter rt)
        {
            this.data = data;
            this.rt = rt;
        }

        private int Take(int n)
        {
            if (n > data.Length - At)
                throw new Violation("truncated message");
            At += n;
            return At - n;
        }

        private long U64() => BinaryPrimitives.ReadInt64LittleEndian(data.AsSpan(Take(8), 8));

        /// <summary>A count of items, each at least minimum bytes long.</summary>
        private int Count(int minimum)
        {
            long n = BinaryPrimitives.ReadUInt32LittleEndian(data.AsSpan(Take(4), 4));
            if (n * minimum > data.Length - At)
                throw new Violation("count exceeds the message");
            return (int)n;
        }

        private byte[] Bytes()
        {
            int n = Count(1);
            return data.AsSpan(Take(n), n).ToArray();
        }

        private List<object?> Items(int depth)
        {
            int n = Count(1);
            var items = new List<object?>(n);
            for (int i = 0; i < n; i++)
                items.Add(Value(depth + 1));
            return items;
        }

        internal object? Value(int depth)
        {
            if (depth > MaxDepth)
                throw new Violation("value nested too deeply");
            char tag = (char)data[Take(1)];
            switch (tag)
            {
                case 'N': return null;
                case 'F': case 'T': return tag == 'T';
                case 'i': return U64();
                case 'I': return Big();
                case 'f': return BitConverter.Int64BitsToDouble(U64());
                case 'c': return new Complex(BitConverter.Int64BitsToDouble(U64()), BitConverter.Int64BitsToDouble(U64()));
                case 's': return String(Bytes());
                case 'b': return Bytes();
                case 'B': return new PyByteArray(Bytes());
                case 'l': return Items(depth);
                case 't': return new PyTuple(Items(depth));
                case 'S': return new PySet(Items(depth));
                case 'z': return new PyFrozenSet(Items(depth));
                case 'd':
                {
                    int n = Count(2);
                    var items = new List<KeyValuePair<object?, object?>>(n);
                    for (int i = 0; i < n; i++)
                    {
                        var key = Value(depth + 1);
                        items.Add(new(key, Value(depth + 1)));
                    }
                    return new PyDict(items);
                }
                case 'h': return new PyObject(rt, U64());
                default: throw new Violation($"unknown value tag 0x{(int)tag:x2}");
            }
        }

        /// <summary>An int beyond 64 bits, which must be in canonical form.</summary>
        private BigInteger Big()
        {
            string text = Encoding.Latin1.GetString(Bytes());
            bool negative = text.StartsWith('-');
            string digits = negative ? text[1..] : text;
            if (!digits.StartsWith("0x", StringComparison.Ordinal) || digits.Length == 2 || digits[2] == '0')
                throw new Violation("invalid integer");
            foreach (char c in digits.AsSpan(2))
                if (!(c is >= '0' and <= '9' or >= 'a' and <= 'f'))
                    throw new Violation("invalid integer");
            var n = BigInteger.Parse("0" + digits[2..], NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture);
            if (negative)
                n = -n;
            if (n >= long.MinValue && n <= long.MaxValue)
                throw new Violation("integer should have been sent as 'i'");
            return n;
        }
    }

    /// <summary>
    /// The string of UTF-8 in which a lone surrogate may take its three-byte
    /// form (CPython's surrogatepass); anything else, such as an overlong form,
    /// is a violation.
    /// </summary>
    internal static string String(byte[] b)
    {
        var o = new StringBuilder(b.Length);
        for (int i = 0; i < b.Length;)
        {
            int c = b[i++];
            int more = c < 0x80 ? 0 : c >= 0xc2 && c < 0xe0 ? 1 : c >= 0xe0 && c < 0xf0 ? 2 : c >= 0xf0 && c < 0xf5 ? 3 : -1;
            if (more < 0 || more > b.Length - i)
                throw new Violation("invalid UTF-8");
            c &= 0x7f >> more;
            for (int k = 0; k < more; k++)
            {
                int t = b[i++];
                if ((t & 0xc0) != 0x80)
                    throw new Violation("invalid UTF-8");
                c = c << 6 | (t & 0x3f);
            }
            if (more == 2 && c < 0x800 || more == 3 && (c < 0x10000 || c > 0x10ffff))
                throw new Violation("invalid UTF-8");
            if (c < 0x10000)
                o.Append((char)c);
            else
                o.Append(char.ConvertFromUtf32(c));
        }
        return o.ToString();
    }
}
