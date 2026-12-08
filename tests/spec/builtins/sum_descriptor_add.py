# spec: PLS-315 19.3.35, 7.6.2, 7.3.2, 10.3
# description: sum() adds each item as BinaryOp does, so an __add__ or
# __radd__ that is a descriptor's Python __get__, a property, a
# staticmethod or a classmethod gives the callable, read once per
# addition; NotImplemented from it falls back to the other operand, and a
# getter's error propagates.
from harness import *
log = []
class D:
    def __init__(self, n): self.n = n
    def __get__(self, o, t):
        log.append(("get", self.n))
        return lambda other: (log.append((self.n, type(other).__name__)), NotImplemented if isinstance(other, str) else 10)[1]
class C:
    __add__ = D("add"); __radd__ = D("radd")
class P:
    __add__ = property(lambda s: (lambda o: 7))
class Stat:
    __add__ = staticmethod(lambda o: 8)
class Bad:
    __add__ = property(lambda s: 1 / 0)
class Cm:
    __radd__ = classmethod(lambda cls, o: cls.__name__)
def run(f):
    try: r = f()
    except Exception as e: r = type(e).__name__
    taken = list(log); log.clear()
    return r, taken
def check():
    assert_eq(run(lambda: sum([C(), 1], 0)), (11, [('get', 'radd'), ('radd', 'int')]))
    assert_eq(run(lambda: sum([C()], C())), (10, [('get', 'add'), ('add', 'C')]))
    assert_eq(run(lambda: sum([1], C())), (10, [('get', 'add'), ('add', 'int')]))
    assert_eq(run(lambda: sum(["s"], C())), ('TypeError', [('get', 'add'), ('add', 'str')]))
    assert_eq(run(lambda: sum([P(), P()], P())), ('TypeError', []))
    assert_eq(run(lambda: sum([1], Stat())), (8, []))
    assert_eq(run(lambda: sum([1], Bad())), ('ZeroDivisionError', []))
    assert_eq(run(lambda: sum([Cm()], 0)), ('Cm', []))
    assert_eq(run(lambda: sum((x for x in [C(), C()]), 0)), (10, [('get', 'radd'), ('radd', 'int'), ('get', 'radd'), ('radd', 'int')]))
check()
def local():
    check()
local()
