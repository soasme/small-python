# spec: PLS-315 23.6, 7.3.2, 7.5.3, 10.3
# description: printf-style formatting tests whether values has
# __getitem__, __index__, __int__ or __float__ on its type alone and calls
# the method found by LookupSpecial once per conversion, so a descriptor's
# Python __get__, a property, a staticmethod or a classmethod runs once,
# and a type that lacks the method is never read.
from harness import *
log = []
class D:
    def __init__(self, n, v): self.n = n; self.v = v
    def __get__(s, o, t): log.append(s.n); return lambda *a: (log.append((s.n,) + a), s.v)[1]
class Dm:
    __getitem__ = D("getitem", "v")
class Pm:
    __getitem__ = property(lambda s: (lambda k: (log.append(("p", k)), 7)[1]))
class Sm:
    __getitem__ = staticmethod(lambda k: (log.append(("s", k)), k * 2)[1])
class Cm:
    __getitem__ = classmethod(lambda c, k: (log.append((c.__name__, k)), 1.5)[1])
class Bad:
    __getitem__ = property(lambda s: 1 / 0)
class I:
    __index__ = D("index", 5)
class F:
    __float__ = D("float", 2.5)
class N:
    __int__ = D("int", 7)
class Pi:
    __index__ = property(lambda s: (lambda: (log.append("pidx"), 9)[1]))
def run(f):
    try: r = f()
    except Exception as e: r = type(e).__name__
    taken = list(log); log.clear()
    return r, taken
def check():
    assert_eq(run(lambda: "%(a)s-%(b)s" % Dm()), ("v-v", ["getitem", ("getitem", "a"), "getitem", ("getitem", "b")]))
    assert_eq(run(lambda: "%(a)d %(b)r" % Pm()), ("7 7", [("p", "a"), ("p", "b")]))
    assert_eq(run(lambda: "%(ab)s" % Sm()), ("abab", [("s", "ab")]))
    assert_eq(run(lambda: "%(q).1f" % Cm()), ("1.5", [("Cm", "q")]))
    assert_eq(run(lambda: b"%(a)d" % Pm()), (b"7", [("p", b"a")]))
    assert_eq(run(lambda: "%(a)s" % Bad()), ("ZeroDivisionError", []))
    assert_eq(run(lambda: "%d %x %c" % (I(), I(), I())), ("5 5 \x05", ["index", ("index",)] * 3))
    assert_eq(run(lambda: "%f %d" % (F(), N())), ("2.500000 7", ["float", ("float",), "int", ("int",)]))
    assert_eq(run(lambda: "%x|%o|%c" % (Pi(), Pi(), Pi())), ("9|11|\t", ["pidx"] * 3))
    assert_eq(run(lambda: "%x" % F()), ("TypeError", []))
    assert_eq(run(lambda: "%d" % F()), ("TypeError", []))
    assert_eq(run(lambda: b"%x" % Pi()), (b"9", ["pidx"]))
check()
def local():
    check()
local()
