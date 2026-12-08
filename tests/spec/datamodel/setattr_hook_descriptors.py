# spec: PLS-315 7.3.7, 7.3.9, 7.3.3, 7.3.2, 10.3
# description: attribute assignment and deletion call __setattr__ and
# __delattr__ with CallSpecial, so a descriptor's Python __get__, a
# property, a staticmethod or a classmethod gives the callable, read once
# per store, for every target form, setattr and delattr, and on a class
# whose metaclass defines the hook; an error from the read propagates.
from harness import *
L = []
class G:
    def __init__(s, kind): s.kind = kind
    def __get__(s, o, t):
        L.append(("get", s.kind))
        return lambda *a: L.append((s.kind,) + a)
class C:
    __setattr__ = G("set"); __delattr__ = G("del")
    b = 0
class P:
    __setattr__ = property(lambda s: (lambda n, v: L.append(("pset", n, v))))
    __delattr__ = property(lambda s: (lambda n: L.append(("pdel", n))))
    b = 0
class S:
    __setattr__ = staticmethod(lambda *a: L.append(("sset", len(a))))
    __delattr__ = classmethod(lambda c, n: L.append(("cdel", c.__name__, n)))
    b = 0
class Bad:
    __setattr__ = property(lambda s: 1 / 0)
class MG:
    def __get__(s, o, t): L.append(("mget", o.__name__)); return lambda n, v=None: L.append((n, v))
class M(type):
    __setattr__ = MG(); __delattr__ = MG()
class K(metaclass=M): pass
def taken():
    t = list(L); L.clear()
    return t
def forms(o):
    setattr(o, "a", 1); delattr(o, "a")
    o.a = o.b = 1
    o.b += 1
    for o.c in (1, 2): pass
    o.x, o.y = 1, 2
    del o.a
    o.__setattr__("q", 2)
    return taken()
def check():
    s, d = ("get", "set"), ("get", "del")
    assert_eq(forms(C()), [s, ("set", "a", 1), d, ("del", "a"), s, ("set", "a", 1), s, ("set", "b", 1), s, ("set", "b", 1),
                           s, ("set", "c", 1), s, ("set", "c", 2), s, ("set", "x", 1), s, ("set", "y", 2), d, ("del", "a"),
                           s, ("set", "q", 2)])
    assert_eq(forms(P()), [("pset", "a", 1), ("pdel", "a"), ("pset", "a", 1), ("pset", "b", 1), ("pset", "b", 1), ("pset", "c", 1),
                           ("pset", "c", 2), ("pset", "x", 1), ("pset", "y", 2), ("pdel", "a"), ("pset", "q", 2)])
    assert_eq(forms(S()), [("sset", 2), ("cdel", "S", "a"), ("sset", 2), ("sset", 2), ("sset", 2), ("sset", 2), ("sset", 2),
                           ("sset", 2), ("sset", 2), ("cdel", "S", "a"), ("sset", 2)])
    def store(): Bad().z = 1
    for f in (store, lambda: setattr(Bad(), "z", 1)):
        try: f()
        except ZeroDivisionError: pass
        else: raise AssertionError("no error")
    K.a = 1; del K.b; setattr(K, "c", 2); delattr(K, "d")
    assert_eq(taken(), [("mget", "K"), ("a", 1), ("mget", "K"), ("b", None), ("mget", "K"), ("c", 2), ("mget", "K"), ("d", None)])
check()
def local():
    check()
local()
