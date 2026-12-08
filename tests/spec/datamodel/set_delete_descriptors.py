# spec: PLS-315 7.3.8, 7.3.9, 10.3, 7.3.2
# description: storing to or deleting an attribute that a data descriptor
# owns calls the descriptor's __set__ or __delete__ through LookupSpecial,
# so a __set__ or __delete__ that is itself a descriptor's Python __get__,
# a property, a staticmethod or a classmethod gives the callable, read once
# per store; an error from the read propagates.
from harness import *
L = []
class G:
    def __init__(s, n): s.n = n
    def __get__(s, o, t): L.append(("get", s.n, type(o).__name__)); return lambda *a: L.append((s.n, len(a)))
class D1:
    def __get__(s, o, t): return 0
    __set__ = G("set"); __delete__ = G("del")
class D2:
    def __get__(s, o, t): return 0
    __set__ = property(lambda d: lambda o, v: L.append(("pset", v)))
    __delete__ = property(lambda d: lambda o: L.append("pdel"))
class D3:
    def __get__(s, o, t): return 0
    __set__ = staticmethod(lambda *a: L.append(("sset", len(a))))
    __delete__ = classmethod(lambda c, *a: L.append(("cdel", c.__name__, len(a))))
class D4:
    def __get__(s, o, t): return 0
    __set__ = property(lambda d: 1 / 0)
class E:
    a = D1(); b = D2(); c = D3(); d = D4()
def taken():
    t = list(L); L.clear()
    return t
def forms():
    e = E()
    setattr(e, "a", 5); e.a = 1; e.a += 1; del e.a; delattr(e, "a")
    setattr(e, "b", 5); e.b = 1; e.b += 1; del e.b; delattr(e, "b")
    setattr(e, "c", 5); e.c = 1; e.c += 1; del e.c; delattr(e, "c")
    for e.c in (1,): pass
    return taken()
def check():
    s, d = ("get", "set", "D1"), ("get", "del", "D1")
    assert_eq(forms(), [s, ("set", 2), s, ("set", 2), s, ("set", 2), d, ("del", 1), d, ("del", 1),
                        ("pset", 5), ("pset", 1), ("pset", 1), "pdel", "pdel",
                        ("sset", 2), ("sset", 2), ("sset", 2), ("cdel", "D3", 1), ("cdel", "D3", 1), ("sset", 2)])
    def store(): E().d = 1
    for f in (store, lambda: setattr(E(), "d", 1)):
        try: f()
        except ZeroDivisionError: pass
        else: raise AssertionError("no error")
check()
def local():
    check()
local()
