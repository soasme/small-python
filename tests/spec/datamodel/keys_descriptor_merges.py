# spec: PLS-315 13.2.3, 13.3.4, 26.1.1, 7.3.3, 10.3
# description: a dictionary display, a ** argument, dict(), dict.update and
# |= read keys with GetAttribute, so a descriptor's Python __get__, a
# property, a staticmethod, a classmethod or __getattr__ gives the method:
# a display or call reads it once, dict() and update test for it first
# and read it again; an error from the read propagates, an AttributeError
# in the test makes the source a sequence of pairs, and keys() must
# return an iterable.
from harness import *
L = []
class G:
    def __get__(s, o, t): L.append("get"); return lambda: (L.append("call"), ["a"])[1]
class C:
    keys = G()
    def __getitem__(s, k): return 7
class P:
    keys = property(lambda s: (L.append("prop"), lambda: ["a"])[1])
    def __getitem__(s, k): return 7
class St:
    keys = staticmethod(lambda: (L.append("s"), ["a"])[1])
    def __getitem__(s, k): return 1
class Cm:
    keys = classmethod(lambda c: (L.append(c.__name__), ["a"])[1])
    def __getitem__(s, k): return 2
class Ga:
    def __getattr__(s, n): L.append(n); return lambda: ["a"]
    def __getitem__(s, k): return 3
class AE:
    @property
    def keys(s):
        L.append("ae")
        raise AttributeError("no")
    def __iter__(s): return iter([("a", 4)])
class ZE:
    keys = property(lambda s: 1 / 0)
class NI:
    keys = property(lambda s: lambda: 5)
class Once:
    def __init__(s): s.n = 0
    @property
    def keys(s):
        s.n += 1
        if s.n == 2: raise AttributeError("second")
        return lambda: ["a"]
    def __getitem__(s, k): return 5
def f(**k): return k
def forms(o):
    out = []
    def ior():
        d = {}
        d |= o
        return d
    def update():
        d = {}
        d.update(o)
        return d
    for t in (lambda: {**o}, lambda: f(**o), lambda: {"x": 0, **o}, lambda: dict(o), update, ior, lambda: dict(o, z=1)):
        if isinstance(o, Once): o.n = 0
        try: r = t()
        except Exception as e: r = type(e).__name__
        out.append((r, list(L))); L.clear()
    return out
def check():
    def merged(v, once, twice):
        return [({"a": v}, once), ({"a": v}, once), ({"x": 0, "a": v}, once), ({"a": v}, twice), ({"a": v}, twice),
                ({"a": v}, twice), ({"a": v, "z": 1}, twice)]
    assert_eq(forms(C()), merged(7, ["get", "call"], ["get", "get", "call"]))
    assert_eq(forms(P()), merged(7, ["prop"], ["prop", "prop"]))
    assert_eq(forms(St()), merged(1, ["s"], ["s"]))
    assert_eq(forms(Cm()), merged(2, ["Cm"], ["Cm"]))
    assert_eq(forms(Ga()), merged(3, ["keys"], ["keys", "keys"]))
    assert_eq(forms(AE())[3:], [({"a": 4}, ["ae"]), ({"a": 4}, ["ae"]), ({"a": 4}, ["ae"]), ({"a": 4, "z": 1}, ["ae"])])
    assert_eq([r for r, _ in forms(ZE())], ["ZeroDivisionError"] * 7)
    assert_eq([r for r, _ in forms(NI())], ["TypeError"] * 7)
    assert_eq([r for r, _ in forms(Once())], [{"a": 5}, {"a": 5}, {"x": 0, "a": 5}] + ["AttributeError"] * 4)
    try: dict(NI())
    except TypeError as e: assert_eq(str(e), "NI.keys() must return an iterable, not int")
check()
def local():
    check()
local()
