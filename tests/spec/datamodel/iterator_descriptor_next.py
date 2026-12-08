# spec: PLS-315 7.7.1, 7.7.2, 13.16.3, 27.1.6, 10.3
# description: GetIterator accepts an __iter__ result whose type has any
# __next__ in its MRO, even None or a descriptor, without reading it;
# IteratorStep then looks __next__ up as a special method, so a
# staticmethod, a classmethod, a descriptor's Python __get__ and a property
# give the callable, read once per step, for for loops, comprehensions,
# yield from, zip, enumerate, map, filter and the consuming builtins; a
# getter's error propagates and a StopIteration ends the iteration.
from harness import *
log = []
class Count:
    def __init__(self, n): self.n = n
    def step(self):
        if self.n == 0: raise StopIteration(42)
        self.n -= 1
        return self.n
class Desc:
    def __get__(self, o, t):
        log.append("get")
        return o.step
class Described(Count):
    def __iter__(self): return self
    __next__ = Desc()
class Property(Count):
    def __iter__(self): return self
    __next__ = property(lambda self: self.step)
class NativeProperty:
    def __init__(self, n): self.it = iter(range(n - 1, -1, -1))
    def __iter__(self): return self
    __next__ = property(lambda self: self.it.__next__)
class Static:
    def __iter__(self): return self
    __next__ = staticmethod(lambda: log.append("static") or 1)
class Class:
    def __iter__(self): return self
    __next__ = classmethod(lambda cls: (_ for _ in ()).throw(StopIteration))
class Bad:
    def __iter__(self): return self
    __next__ = property(lambda self: 1 / 0)
class NoneNext:
    def __iter__(self): return self
    __next__ = None
def gen(d):
    r = yield from d
    log.append(("returned", r))
def run(f):
    try: result = f()
    except Exception as e: result = type(e).__name__
    taken = list(log); log.clear()
    return result, taken
def check():
    assert_eq(run(lambda: iter(Described(1)).n), (1, []))
    assert_eq(run(lambda: type(iter(NoneNext())).__name__), ("NoneNext", []))
    assert_eq(run(lambda: [x for x in NoneNext()]), ("TypeError", []))
    for cls in (Described, Property, NativeProperty):
        gets = ["get"] if cls is Described else []
        assert_eq(run(lambda: [x for x in cls(3)]), ([2, 1, 0], gets * 4))
        assert_eq(run(lambda: list(zip(cls(3), cls(2)))), ([(2, 1), (1, 0)], gets * 6))
        assert_eq(run(lambda: list(gen(cls(2)))), ([1, 0], gets * 3 + [("returned", None if cls is NativeProperty else 42)]))
        assert_eq(run(lambda: list(enumerate(cls(2)))), ([(0, 1), (1, 0)], gets * 3))
        assert_eq(run(lambda: list(map(str, cls(2)))), (["1", "0"], gets * 3))
        assert_eq(run(lambda: list(filter(None, cls(3)))), ([2, 1], gets * 4))
        assert_eq(run(lambda: (sorted(cls(3)), sum(cls(3)), max(cls(3)))), (([0, 1, 2], 3, 2), gets * 12))
        assert_eq(run(lambda: [*cls(2), *cls(1)]), ([1, 0, 0], gets * 5))
        assert_eq(run(lambda: "-".join(map(str, cls(3)))), ("2-1-0", gets * 4))
        assert_eq(run(lambda: next(iter(cls(1)))), (0, gets))
        assert_eq(run(lambda: 0 in cls(3)), (True, gets * 3))
    assert_eq(run(lambda: [next(x) for x in [Static()]] + list(zip(range(2), Static()))), ([1, (0, 1), (1, 1)], ["static"] * 3))
    g = gen(Static())
    assert_eq(run(lambda: (next(g), g.send(None))), ((1, 1), ["static"] * 2))
    assert_eq(run(lambda: list(Class())), ([], []))
    assert_eq(run(lambda: list(Bad())), ("ZeroDivisionError", []))
    assert_eq(run(lambda: [x for x in Bad()]), ("ZeroDivisionError", []))
    assert_eq(run(lambda: list(gen(Bad()))), ("ZeroDivisionError", []))
    assert_eq(run(lambda: list(zip(Bad()))), ("ZeroDivisionError", []))
check()
def local():
    check()
local()
