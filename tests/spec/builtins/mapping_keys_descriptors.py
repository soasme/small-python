# spec: PLS-315 13.2.3, 13.3.4, 26.1.1, 10.3
# description: Dictionary displays, ** call arguments, dict() and
# dict.update() call keys and __getitem__ supplied by a descriptor whose
# __get__ returns a callable instance, by a static or class method or by a
# callable instance, and iteration calls such an __iter__, each in turn.
from harness import *
log = []
class Call:
    def __init__(s, f): s.f = f
    def __call__(s, *a): return s.f(*a)
class Dsc:
    def __init__(s, f): s.f = f
    def __get__(s, o, t): return Call(lambda *a: s.f(o, *a))
forms = [
    Dsc,
    lambda f: staticmethod(lambda *a: f(None, *a)),
    lambda f: classmethod(lambda c, *a: f(c, *a)),
    lambda f: Call(lambda *a: f(None, *a)),
]
def keys(s): log.append("keys"); return ["a", "b"]
def getitem(s, k): log.append(k); return k * 2
def iterate(s): log.append("iter"); return iter([1, 2])
def call(*a, **k): return a, k
def check():
    for w in forms:
        M = type("M", (), {"keys": w(keys), "__getitem__": w(getitem), "__iter__": w(iterate)})
        del log[:]
        d = {}
        d.update(M())
        assert_eq(({**M()}, call(**M()), dict(M()), d), ({"a": "aa", "b": "bb"}, ((), {"a": "aa", "b": "bb"}), {"a": "aa", "b": "bb"}, {"a": "aa", "b": "bb"}))
        assert_eq(log, ["keys", "a", "b"] * 4)
        del log[:]
        assert_eq((call(*M()), list(M()), set(M()), sorted(M()), 2 in M()), (((1, 2), {}), [1, 2], {1, 2}, [1, 2], True))
        assert_eq(log, ["iter"] * 5)
check()
def local():
    check()
local()
