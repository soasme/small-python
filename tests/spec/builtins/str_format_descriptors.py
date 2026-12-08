# spec: PLS-315 23.4, 19.3.16, 7.3.2, 10.3
# description: str.format and str.format_map call a field's __format__ and
# an index step's __getitem__ (or a dict subclass's __missing__) through
# LookupSpecial, so one that is a descriptor's Python __get__, a property,
# a staticmethod or a classmethod gives the callable, read once per field;
# an error from the read propagates. Any number of arguments may be given.
from harness import *
L = []
class G:
    def __init__(s, r): s.r = r
    def __get__(s, o, t): L.append(("get", type(o).__name__)); return lambda *a: (L.append(a), s.r)[1]
class A:
    __format__ = G("F"); __getitem__ = G("I")
class B:
    __format__ = property(lambda s: lambda spec: (L.append(("pf", spec)), "P")[1])
    __getitem__ = property(lambda s: lambda k: (L.append(("pi", k)), "Q")[1])
class S:
    __format__ = staticmethod(lambda *a: (L.append(("sf", len(a))), "S")[1])
    __getitem__ = classmethod(lambda c, *a: (L.append(("ci", c.__name__, a)), "C")[1])
class Md(dict):
    __missing__ = G("M")
class Bad:
    __format__ = property(lambda s: 1 / 0)
    __getitem__ = property(lambda s: 1 / 0)
class R:
    __format__ = G(5)
def run(f, *args, **kwargs):
    try: r = f.format(*args, **kwargs)
    except Exception as e: r = type(e).__name__
    taken = list(L); L.clear()
    return r, taken
def check():
    a, b, s = A(), B(), S()
    assert_eq(run("{} {:>3}", a, a), ("F F", [("get", "A"), ("",), ("get", "A"), (">3",)]))
    assert_eq(run("{0[k]}|{x[1]:>1}", a, x=a), ("I|I", [("get", "A"), ("k",), ("get", "A"), (1,)]))
    assert_eq(run("{0} {0[k]}", b), ("P Q", [("pf", ""), ("pi", "k")]))
    assert_eq(run("{0:y} {0[2]}", s), ("S C", [("sf", 1), ("ci", "S", (2,))]))
    assert_eq(run("{0[k]!r}", Md()), ("'M'", [("get", "Md"), ("k",)]))
    assert_eq(run("{}", Bad()), ("ZeroDivisionError", []))
    assert_eq(run("{0[k]}", Bad()), ("ZeroDivisionError", []))
    assert_eq(run("{}", R()), ("TypeError", [("get", "R"), ("",)]))
    assert_eq("{a[k]}".format_map({"a": a}), "I")
    assert_eq(taken_all(), [("get", "A"), ("k",)])
    assert_eq("{0:<} {0[k]} {x[2]}".format(a, x=b), "F I Q")
    assert_eq(taken_all(), [("get", "A"), ("<",), ("get", "A"), ("k",), ("pi", 2)])
    class P:
        def __format__(s, spec): L.append(spec); return "P" + spec
    many = list(range(8)) + [P()]
    assert_eq(("{8:a}".format(*many), "{8:b}{x:c}".format(*many, x=P()), str.format("{8:d}", *many),
               "{0}{1}{2}{3}{4}{5}{6}{7}{8:e}".format(0, 1, 2, 3, 4, 5, 6, 7, P())),
              ("Pa", "PbPc", "Pd", "01234567Pe"))
    assert_eq(taken_all(), ["a", "b", "c", "d", "e"])
def taken_all():
    t = list(L); L.clear()
    return t
check()
def local():
    check()
local()
