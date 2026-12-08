# spec: PLS-315 13.3.2, 13.10, 15.5.1, 19.3.13, 19.3.30, 25.1.4, 7.3.2, 10.3
# description: Subscribing, iterating, testing membership in, entering or
# sorting classes, and divmod or pow with a class operand, find __getitem__,
# __iter__, __contains__, __enter__, __lt__, __divmod__, __rdivmod__, __pow__
# or __rpow__ on the metaclass through LookupSpecial, so a descriptor's Python
# __get__, a property, a staticmethod or a classmethod gives the callable; an
# error from the read propagates.
from harness import *
L = []
class G:
    def __init__(s, r): s.r = r
    def __get__(s, o, t): L.append(o.__name__); return lambda *a: (a, s.r)
class Iter:
    def __get__(s, o, t): return lambda: iter([1, 2])
class Enter:
    def __get__(s, o, t): return lambda: "in"
class Contain:
    def __get__(s, o, t): return lambda x: x == 1
def forms(r):
    return [G(r), property(lambda s: lambda *a: (a, r)), staticmethod(lambda *a: (a, r)), classmethod(lambda c, *a: (a, r))]
def check():
    for i, form in enumerate(forms("g")):
        names = ("__getitem__", "__divmod__", "__rdivmod__", "__pow__", "__rpow__")
        M = type("M", (type,), {n: f for n, f in zip(names, [form] * 5)})
        C = M("C", (), {})
        got = [C[1], divmod(C, 2), divmod(2, C), pow(C, 3), pow(3, C), C ** 4]
        assert_eq([r for a, r in got], ["g"] * 6)
        assert_eq([a for a, r in got], [(1,), (2,), (2,), (3,), (3,), (4,)])
        assert_eq(L, ["C"] * 6 if i == 0 else []); L.clear()
    for iterate in (Iter(), property(lambda s: lambda: iter([1, 2])), staticmethod(lambda: iter([1, 2])), classmethod(lambda c: iter([1, 2]))):
        C = type("M", (type,), {"__iter__": iterate})("C", (), {})
        assert_eq((list(C), [x for x in C], 1 in C, 3 not in C, 0 < 1 in C), ([1, 2], [1, 2], True, True, True))
    for contain in (Contain(), property(lambda s: lambda x: x == 1), staticmethod(lambda x: x == 1), classmethod(lambda c, x: x == 1)):
        C = type("M", (type,), {"__contains__": contain})("C", (), {})
        assert_eq((1 in C, 2 in C, 2 not in C), (True, False, True))
    for enter in (Enter(), property(lambda s: lambda: "in"), staticmethod(lambda: "in"), classmethod(lambda c: "in")):
        C = type("M", (type,), {"__enter__": enter, "__exit__": lambda s, *a: True})("C", (), {})
        with C as v:
            raise KeyError(v)
        assert_eq(v, "in")
    Order = type("Order", (type,), {"__lt__": lambda s, o: s.__name__ < o.__name__})
    E, C, D = Order("E", (), {}), Order("C", (), {}), Order("D", (), {})
    assert_eq([k.__name__ for k in sorted([E, C, D])], ["C", "D", "E"])
    items = [D, E, C]
    items.sort(reverse=True)
    assert_eq([k.__name__ for k in items], ["E", "D", "C"])
    M = type("M", (type,), {"__getitem__": property(lambda s: 1 / 0), "__pow__": property(lambda s: 1 / 0)})
    C = M("C", (), {})
    for thunk in (lambda: C[0], lambda: pow(C, 2)):
        try: thunk()
        except ZeroDivisionError: pass
        else: raise AssertionError("no error")
check()
def local():
    check()
local()
