# spec: PLS-315 7.5.3, 7.3.2, 10.3, 19.3.33, 24.1.1, 25.4.2, 13.3.3
# description: ToIndex calls __index__ found by LookupSpecial, so a
# descriptor's Python __get__, a property, a staticmethod or a classmethod
# gives the callable for round's ndigits, bytes and bytearray items, a
# bytearray item store and membership in bytes. SliceIndices converts each
# component separately: one object used as two components is converted
# twice. A bytearray item or slice store converts each stored item, through
# the statement or an explicit __setitem__ call alike.
from harness import *
L = []
class G:
    def __get__(s, o, t): L.append("get"); return lambda: (L.append("call"), 1)[1]
class Desc:
    __index__ = G()
class Prop:
    __index__ = property(lambda s: (L.append("get"), lambda: (L.append("call"), 1)[1])[1])
class Stat:
    __index__ = staticmethod(lambda: (L.append("call"), 1)[1])
class Clm:
    __index__ = classmethod(lambda c: (L.append("call"), 1)[1])
class Plain:
    def __index__(s): L.append("call"); return 1
def run(f):
    r = f()
    taken = list(L); L.clear()
    return r, taken
def check():
    for k in (Desc, Prop, Stat, Clm):
        o = k()
        reads = ["get", "call"] if k in (Desc, Prop) else ["call"]
        assert_eq(run(lambda: round(1.25, o)), (1.2, reads))
        assert_eq(run(lambda: bytes([o, o])), (b"\x01\x01", reads * 2))
        assert_eq(run(lambda: bytearray([o])), (bytearray(b"\x01"), reads))
        b = bytearray(b"z")
        b[0] = o
        assert_eq((b, L[:]), (bytearray(b"\x01"), reads)); L.clear()
        assert_eq(run(lambda: o in b"\x01"), (True, reads))
        assert_eq(run(lambda: list(range(10))[o::o]), (list(range(1, 10)), reads * 2))
    o = Plain()
    for f, r in ((lambda: list(range(10))[o::o], list(range(1, 10))), (lambda: "abcdef"[o:o], ""), (lambda: (1, 2, 3)[o::o], (2, 3)),
                 (lambda: slice(o, None, o).indices(5), (1, 5, 1)), (lambda: range(10)[o::o], range(1, 10)),
                 (lambda: bytes(memoryview(b"abcdef")[o::o]), b"bcdef"), (lambda: b"abcdef"[o::o], b"bcdef"),
                 (lambda: list(range(10))[o:o:o], [])):
        assert_eq(run(f), (r, ["call"] * (3 if r == [] else 2)))
    x = list(range(5)); del x[o::o]
    assert_eq((x, L[:]), ([0], ["call", "call"])); L.clear()
    x = list(range(5)); x[o::o] = [9, 9, 9, 9]
    assert_eq((x, L[:]), ([0, 9, 9, 9, 9], ["call", "call"])); L.clear()
    b = bytearray(b"abcde"); b[o::o] = b"zzzz"
    assert_eq((b, L[:]), (bytearray(b"azzzz"), ["call"] * 4)); L.clear()
    for value in ([o, o], (o, o), iter([o, o])):
        b = bytearray(b"zz"); b[0:1] = value
        assert_eq((list(b), L[:]), ([1, 1, 122], ["call", "call"])); L.clear()
    b = bytearray(b"zz"); b.__setitem__(slice(0, 1), [o])
    assert_eq((list(b), L[:]), ([1, 122], ["call"])); L.clear()
    b = bytearray(b"zz"); b.__setitem__(o, o); bytearray.__setitem__(b, 0, Prop())
    assert_eq((list(b), L[:]), ([1, 1], ["call", "call", "get", "call"])); L.clear()
    class X: pass
    for value in ([o, "x"], [X()]):
        b = bytearray(b"zz")
        try: b[0:2] = value
        except TypeError as e: assert_eq((str(e).endswith("cannot be interpreted as an integer"), list(b)), (True, [122, 122]))
        L.clear()
check()
def local():
    check()
local()
