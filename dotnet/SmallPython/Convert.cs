using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Numerics;
using System.Reflection;

namespace SmallPython;

/// <summary>The conversions of Interpreter.ToValue and PyObject.As, run while the interpreter is entered.</summary>
internal static unsafe class Convert
{
    /// <summary>x as an owned engine reference.</summary>
    public static nint Ref(Interpreter py, nint ctx, object? x)
    {
        switch (x)
        {
            case null:
                return py.Made(Native.spy_none(ctx));
            case PyObject v:
                if (v.Interpreter != py) throw new PythonException("ValueError", "the value belongs to another interpreter");
                return Native.spy_retain(v.Ptr);
            case HostFunction f:
                return py.NewFunction("function", f);
            case bool b:
                return py.Made(Native.spy_bool(ctx, b ? 1 : 0));
            case long or int or short or sbyte or byte or ushort or uint:
                return py.Made(Native.spy_int(ctx, System.Convert.ToInt64(x, CultureInfo.InvariantCulture)));
            case ulong n:
                return n <= long.MaxValue ? py.Made(Native.spy_int(ctx, (long)n)) : throw Overflow();
            case BigInteger n:
                return n >= long.MinValue && n <= long.MaxValue ? py.Made(Native.spy_int(ctx, (long)n)) : throw Overflow();
            case double or float:
                return py.Made(Native.spy_float(ctx, System.Convert.ToDouble(x, CultureInfo.InvariantCulture)));
            case string or char:
                fixed (byte* s = Text.Encode(x.ToString()!, out int length)) return py.Made(Native.spy_string(ctx, s, (nuint)length));
            case byte[] b:
                fixed (byte* p = b) return py.Made(Native.spy_bytes(ctx, p, (nuint)b.Length));
            case PyTuple t:
                var items = new nint[t.Count];
                try
                {
                    for (int i = 0; i < items.Length; i++) items[i] = Ref(py, ctx, t[i]);
                    fixed (nint* p = items) return py.Made(Native.spy_tuple(ctx, (nuint)items.Length, p));
                }
                finally
                {
                    foreach (nint item in items) Native.spy_release(item);
                }
            case IDictionary d:
                return Dict(py, ctx, Entries(d));
            case IList l:
                nint list = py.Made(Native.spy_list(ctx));
                try
                {
                    foreach (object? item in l)
                    {
                        nint i = Ref(py, ctx, item);
                        try
                        {
                            py.Check(Native.spy_list_append(ctx, list, i));
                        }
                        finally
                        {
                            Native.spy_release(i);
                        }
                    }
                }
                catch
                {
                    Native.spy_release(list);
                    throw;
                }
                return list;
        }
        Type type = x.GetType();
        if (IsRecord(type))
            return Dict(py, ctx, Properties(type).Select(p => ((object?)p.Name, p.GetValue(x))));
        throw new PythonException("TypeError", "cannot convert " + type.FullName + " to a Python value");
    }

    // A generic dictionary enumerates KeyValuePairs; its IDictionaryEnumerator gives DictionaryEntries.
    private static IEnumerable<(object?, object?)> Entries(IDictionary d)
    {
        for (IDictionaryEnumerator e = d.GetEnumerator(); e.MoveNext();) yield return (e.Key, e.Value);
    }

    private static nint Dict(Interpreter py, nint ctx, IEnumerable<(object? Key, object? Value)> pairs)
    {
        nint dict = py.Made(Native.spy_dict(ctx));
        try
        {
            foreach ((object? key, object? value) in pairs)
            {
                nint k = Ref(py, ctx, key);
                try
                {
                    nint i = Ref(py, ctx, value);
                    try
                    {
                        py.Check(Native.spy_set_item(ctx, dict, k, i));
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
            }
        }
        catch
        {
            Native.spy_release(dict);
            throw;
        }
        return dict;
    }

    // A C# record, class or struct: the compiler gives both PrintMembers.
    private static bool IsRecord(Type type) =>
        type.GetMethod("PrintMembers", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public) is not null;

    private static IEnumerable<PropertyInfo> Properties(Type type) =>
        type.GetProperties(BindingFlags.Instance | BindingFlags.Public).Where(p => p.CanRead && p.GetIndexParameters().Length == 0);

    private static readonly Dictionary<Type, (BigInteger, BigInteger)> Integers = new()
    {
        [typeof(long)] = (long.MinValue, long.MaxValue), [typeof(int)] = (int.MinValue, int.MaxValue),
        [typeof(short)] = (short.MinValue, short.MaxValue), [typeof(sbyte)] = (sbyte.MinValue, sbyte.MaxValue),
        [typeof(ulong)] = (ulong.MinValue, ulong.MaxValue), [typeof(uint)] = (uint.MinValue, uint.MaxValue),
        [typeof(ushort)] = (ushort.MinValue, ushort.MaxValue), [typeof(byte)] = (byte.MinValue, byte.MaxValue),
    };

    private static readonly Type[] Sequences =
    {
        typeof(List<>), typeof(IList<>), typeof(ICollection<>), typeof(IEnumerable<>), typeof(IReadOnlyList<>), typeof(IReadOnlyCollection<>),
    };

    private static readonly Type[] Mappings = { typeof(Dictionary<,>), typeof(IDictionary<,>), typeof(IReadOnlyDictionary<,>) };

    /// <summary>The borrowed value v decoded into type.</summary>
    public static object? Decode(Interpreter py, nint v, Type type)
    {
        nint ctx = py.Context;
        int kind = Native.spy_type(v);
        Type? inner = Nullable.GetUnderlyingType(type);
        if (kind == Native.None && (inner is not null || (!type.IsValueType && type != typeof(PyObject))))
            return null;
        type = inner ?? type;
        if (type == typeof(PyObject))
            return new PyObject(py, Native.spy_retain(v));
        if (type == typeof(object))
            return Natural(py, v);
        if (type == typeof(bool))
            return kind == Native.Bool ? Native.spy_truth(ctx, v) != 0 : throw new PythonException("TypeError", "expected bool");
        if (type == typeof(BigInteger))
        {
            if (kind == Native.Int)
                return BigInteger.Parse(py.Wrap(Native.spy_repr(ctx, v)).As<string>(), CultureInfo.InvariantCulture);
            return new BigInteger(AsInt(ctx, v));
        }
        if (Integers.TryGetValue(type, out (BigInteger Min, BigInteger Max) range))
        {
            var n = (BigInteger)Decode(py, v, typeof(BigInteger))!;
            if (n < range.Min || n > range.Max) throw Overflow();
            return System.Convert.ChangeType((decimal)n, type, CultureInfo.InvariantCulture);
        }
        if (type == typeof(double) || type == typeof(float))
        {
            double x;
            if (Native.spy_as_float(ctx, v, &x) != 0) throw Native.TakeError(ctx);
            return type == typeof(double) ? x : (object)(float)x;
        }
        if (type == typeof(string))
        {
            nuint n;
            byte* s = Native.spy_as_string(ctx, v, &n);
            return s != null ? Text.Decode(s, n) : throw Native.TakeError(ctx);
        }
        if (type == typeof(byte[]) && kind == Native.Bytes)
        {
            nuint n;
            byte* b = Native.spy_as_bytes(ctx, v, &n);
            return new ReadOnlySpan<byte>(b, (int)n).ToArray();
        }
        if (type == typeof(byte[]))
        {
            var bytes = new MemoryStream();
            Each(py, v, item =>
            {
                long n = (long)Decode(py, item, typeof(long))!;
                if (n < 0 || n > 255) throw new PythonException("ValueError", "byte must be in range(0, 256)");
                bytes.WriteByte((byte)n);
            });
            return bytes.ToArray();
        }
        if (type == typeof(PyTuple))
        {
            var items = new List<object?>();
            Each(py, v, item => items.Add(Natural(py, item)));
            return new PyTuple(items);
        }
        if (type.IsArray)
        {
            IList items = Sequence(py, v, type.GetElementType()!);
            Array array = Array.CreateInstance(type.GetElementType()!, items.Count);
            items.CopyTo(array, 0);
            return array;
        }
        if (type.IsGenericType && Sequences.Contains(type.GetGenericTypeDefinition()))
            return Sequence(py, v, type.GetGenericArguments()[0]);
        if (type == typeof(IList) || type == typeof(IEnumerable) || type == typeof(ICollection))
            return Sequence(py, v, typeof(object));
        if (type.IsGenericType && Mappings.Contains(type.GetGenericTypeDefinition()))
            return Mapping(py, v, type.GetGenericArguments()[0], type.GetGenericArguments()[1]);
        if (type == typeof(IDictionary))
            return Mapping(py, v, typeof(object), typeof(object));
        if (IsRecord(type))
            return Record(py, v, type);
        throw new PythonException("TypeError", "cannot decode into " + type.FullName);
    }

    private static IList Sequence(Interpreter py, nint v, Type element)
    {
        var items = (IList)Activator.CreateInstance(typeof(List<>).MakeGenericType(element))!;
        Each(py, v, item => items.Add(Decode(py, item, element)));
        return items;
    }

    private static IDictionary Mapping(Interpreter py, nint v, Type key, Type item)
    {
        var map = (IDictionary)Activator.CreateInstance(typeof(Dictionary<,>).MakeGenericType(key, item))!;
        Pairs(py, v, (k, i) =>
        {
            object k2 = Decode(py, k, key) ?? throw new PythonException("TypeError", "None cannot be a .NET dictionary key");
            map[k2] = Decode(py, i, item);
        });
        return map;
    }

    /// <summary>
    /// A record from the mapping v, by property name: its constructor with the
    /// most parameters receives the properties it names, missing ones their
    /// default, and the other settable properties are set after.
    /// </summary>
    private static object Record(Interpreter py, nint v, Type type)
    {
        var props = Properties(type).ToDictionary(p => p.Name);
        var values = new Dictionary<string, object?>();
        Pairs(py, v, (key, item) =>
        {
            string name = (string)Decode(py, key, typeof(string))!;
            if (props.TryGetValue(name, out PropertyInfo? p)) values[name] = Decode(py, item, p.PropertyType);
        });
        try
        {
            ConstructorInfo? ctor = type.GetConstructors()
                .Where(c => c.GetParameters().All(a => a.Name is not null && props.ContainsKey(a.Name)))
                .OrderByDescending(c => c.GetParameters().Length).FirstOrDefault();
            object? record;
            var given = new HashSet<string>();
            if (ctor is not null)
            {
                ParameterInfo[] parameters = ctor.GetParameters();
                object?[] args = parameters.Select(a =>
                {
                    given.Add(a.Name!);
                    return values.TryGetValue(a.Name!, out object? x) ? x : Default(a.ParameterType);
                }).ToArray();
                record = ctor.Invoke(args);
            }
            else
            {
                record = Activator.CreateInstance(type) ?? throw new MissingMethodException(type.FullName, ".ctor");
            }
            foreach ((string name, object? x) in values)
                if (!given.Contains(name) && props[name].CanWrite) props[name].SetValue(record, x);
            return record;
        }
        catch (Exception e) when (e is not PythonException)
        {
            throw new PythonException("TypeError", "cannot construct " + type.FullName + ": " + (e.InnerException ?? e).Message);
        }
    }

    private static object? Default(Type type) => type.IsValueType ? Activator.CreateInstance(type) : null;

    /// <summary>v as an object receives it.</summary>
    private static object? Natural(Interpreter py, nint v)
    {
        nint ctx = py.Context;
        switch (Native.spy_type(v))
        {
            case Native.None:
                return null;
            case Native.Bool:
                return Native.spy_truth(ctx, v) != 0;
            case Native.Int:
                long n;
                if (Native.spy_as_int(ctx, v, &n) == 0) return n;
                Native.spy_clear_error(ctx);
                return Decode(py, v, typeof(BigInteger));
            case Native.Float:
                return Decode(py, v, typeof(double));
            case Native.String:
                return Decode(py, v, typeof(string));
            case Native.Bytes:
                return Decode(py, v, typeof(byte[]));
            case Native.List:
                return Decode(py, v, typeof(List<object?>));
            case Native.Tuple:
                return Decode(py, v, typeof(PyTuple));
            case Native.Dict:
                return Decode(py, v, typeof(Dictionary<object, object?>));
            default:
                return new PyObject(py, Native.spy_retain(v));
        }
    }

    private static long AsInt(nint ctx, nint v)
    {
        long n;
        return Native.spy_as_int(ctx, v, &n) == 0 ? n : throw Native.TakeError(ctx);
    }

    /// <summary>Calls f with each item of the iterable v, borrowed.</summary>
    private static void Each(Interpreter py, nint v, Action<nint> f)
    {
        nint ctx = py.Context;
        nint it = py.Made(Native.spy_iter(ctx, v));
        try
        {
            for (nint item; (item = Native.spy_next(ctx, it)) != 0;)
            {
                try
                {
                    f(item);
                }
                finally
                {
                    Native.spy_release(item);
                }
            }
            if (Native.ErrorPending(ctx)) throw Native.TakeError(ctx);
        }
        finally
        {
            Native.spy_release(it);
        }
    }

    /// <summary>Calls f with each key of the mapping v and its item, borrowed.</summary>
    private static void Pairs(Interpreter py, nint v, Action<nint, nint> f)
    {
        Each(py, v, key =>
        {
            nint item = py.Made(Native.spy_get_item(py.Context, v, key));
            try
            {
                f(key, item);
            }
            finally
            {
                Native.spy_release(item);
            }
        });
    }

    private static PythonException Overflow() => new("OverflowError", "int out of range for the .NET type");
}
