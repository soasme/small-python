using System;
using System.Text;

namespace SmallPython;

/// <summary>
/// Strings between .NET's UTF-16 and the engine's UTF-8, in which a lone
/// surrogate has its three-byte form (CPython's surrogatepass), so every .NET
/// string reaches the engine and comes back unchanged. Encoding.UTF8 would
/// replace a lone surrogate instead.
/// </summary>
internal static class Text
{
    /// <summary>s as UTF-8, NUL-terminated; its length without the NUL in n.</summary>
    public static byte[] Encode(string s, out int n)
    {
        byte[] b = new byte[s.Length * 3 + 1];
        int k = 0;
        for (int i = 0; i < s.Length; i++)
        {
            int c = s[i];
            if (char.IsHighSurrogate(s[i]) && i + 1 < s.Length && char.IsLowSurrogate(s[i + 1]))
                c = char.ConvertToUtf32(s[i], s[++i]);
            if (c < 0x80) b[k++] = (byte)c;
            else if (c < 0x800)
            {
                b[k++] = (byte)(0xc0 | c >> 6);
                b[k++] = (byte)(0x80 | (c & 0x3f));
            }
            else if (c < 0x10000)
            {
                b[k++] = (byte)(0xe0 | c >> 12);
                b[k++] = (byte)(0x80 | (c >> 6 & 0x3f));
                b[k++] = (byte)(0x80 | (c & 0x3f));
            }
            else
            {
                b[k++] = (byte)(0xf0 | c >> 18);
                b[k++] = (byte)(0x80 | (c >> 12 & 0x3f));
                b[k++] = (byte)(0x80 | (c >> 6 & 0x3f));
                b[k++] = (byte)(0x80 | (c & 0x3f));
            }
        }
        b[k] = 0;
        n = k;
        return b;
    }

    public static byte[] Encode(string s) => Encode(s, out _);

    /// <summary>The engine's UTF-8 at p, n bytes, whose sequences the engine made.</summary>
    public static unsafe string Decode(byte* p, nuint n)
    {
        var s = new StringBuilder((int)n);
        byte* end = p + n;
        while (p < end)
        {
            int c = *p++;
            int more = c >= 0xf0 ? 3 : c >= 0xe0 ? 2 : c >= 0xc0 ? 1 : 0;
            c &= more != 0 ? 0x3f >> more : 0x7f;
            while (more-- > 0 && p < end) c = c << 6 | (*p++ & 0x3f);
            if (c >= 0x10000)
            {
                s.Append((char)(0xd800 + ((c - 0x10000) >> 10)));
                c = 0xdc00 + ((c - 0x10000) & 0x3ff);
            }
            s.Append((char)c);
        }
        return s.ToString();
    }

    /// <summary>The engine's NUL-terminated UTF-8 at p.</summary>
    public static unsafe string Decode(byte* p)
    {
        nuint n = 0;
        while (p[n] != 0) n++;
        return Decode(p, n);
    }
}
