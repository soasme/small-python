# spec: PLS-315 7.7.6, 7.7.7, 7.3.2, 10.3
# description: a sequence iterator's or a reversed iterator's
# __length_hint__ calls its sequence's __len__ as a special method, so a
# descriptor's Python __get__, a property or a staticmethod gives the
# callable, read once per hint; a getter's error propagates.
from harness import *
log = []
class D:
    def __init__(self, f): self.f = f
    def __get__(self, o, t):
        log.append("get")
        return lambda *a: self.f(o, *a)
class C:
    __len__ = D(lambda s: 3)
    __getitem__ = D(lambda s, i: i)
class P:
    __len__ = property(lambda s: (lambda: 2))
    def __getitem__(self, i):
        if i > 1: raise IndexError
        return i
class Stat:
    __len__ = staticmethod(lambda: 4)
    def __getitem__(self, i): return i
class Bad:
    __len__ = property(lambda s: 1 / 0)
    def __getitem__(self, i): return i
def run(f):
    try: r = f()
    except Exception as e: r = type(e).__name__
    taken = list(log); log.clear()
    return r, taken
def check():
    assert_eq(run(lambda: reversed(C()).__length_hint__()), (3, ['get', 'get']))
    assert_eq(run(lambda: iter(C()).__length_hint__()), (3, ['get']))
    assert_eq(run(lambda: list(reversed(C()))), ([2, 1, 0], ['get', 'get', 'get', 'get', 'get']))
    assert_eq(run(lambda: type(reversed(C())).__length_hint__(reversed(C()))), (3, ['get', 'get', 'get']))
    for cls, n, items in ((P, 2, [1, 0]), (Stat, 4, [3, 2, 1, 0])):
        assert_eq(run(lambda: reversed(cls()).__length_hint__()), (n, []))
        assert_eq(run(lambda: iter(cls()).__length_hint__()), (n, []))
        assert_eq(run(lambda: list(reversed(cls()))), (items, []))
    assert_eq(run(lambda: reversed(Bad())), ('ZeroDivisionError', []))
    assert_eq(run(lambda: iter(Bad()).__length_hint__()), ('ZeroDivisionError', []))
check()
def local():
    check()
local()
