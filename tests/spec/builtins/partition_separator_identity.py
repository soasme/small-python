# spec: PLS-315 23.1.5, 24.3
# description: str.partition and rpartition, and those of bytes, return the
# separator they find as the argument object itself, a subclass's instance,
# a bytearray or a memoryview included; a bytearray's are new bytearrays,
# and a separator not found gives empty parts of the receiver's type.
from harness import *

class S(str): pass
class B(bytes): pass

def parts(t):
    return [type(x).__name__ for x in t]

def main():
    s, b, a, m = S(","), B(b","), bytearray(b","), memoryview(b",")
    out = []
    for text, sep in (("a,b", s), (b"a,b", b), (b"a,b", a), (b"a,b", m), (bytearray(b"a,b"), b)):
        for method in ("partition", "rpartition"):
            t = getattr(text, method)(sep)
            out.append((parts(t), t[1] is sep))
    out.append(parts("ab".partition(s)))
    out.append(parts(b"ab".rpartition(a)))
    t = bytearray(b"a,b").partition(a)
    out.append((t[1] == a, t[1] is a))
    return out

expected = [(["str", "S", "str"], True)] * 2 + [(["bytes", "B", "bytes"], True)] * 2 + \
           [(["bytes", "bytearray", "bytes"], True)] * 2 + [(["bytes", "memoryview", "bytes"], True)] * 2 + \
           [(["bytearray", "bytearray", "bytearray"], False)] * 2 + \
           [["str", "str", "str"], ["bytes", "bytes", "bytes"], (True, False)]

assert_eq(main(), expected)
