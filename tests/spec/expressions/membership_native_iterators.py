# spec: PLS-315 7.8.3, 13.10
# description: x in an iterator without __contains__ compares x with each
# item the iterator gives, consuming up to the match; the items of map,
# filter, zip, enumerate, set, str, bytes, dict and range iterators and of
# iter(callable, sentinel) are compared with a Python __eq__ of x, whose
# result decides by its truth, and an error from it propagates.
from harness import *
L = []
class X:
    def __init__(s, r): s.r = r
    def __eq__(s, o): L.append(o); return s.r
    __hash__ = object.__hash__
class Bad:
    def __eq__(s, o): raise KeyError(o)
MAKERS = [("map", lambda: map(int, "123")), ("filter", lambda: filter(None, [0, 1, 2])), ("zip", lambda: zip([1, 2])),
          ("enumerate", lambda: enumerate("ab")), ("str", lambda: iter("ab")), ("range", lambda: iter(range(3))),
          ("sentinel", lambda: iter(iter([1, 2, 3]).__next__, 3)), ("mapped", lambda: map(lambda v: v * 2, [1, 2])),
          ("dict", lambda: iter({1: 2, 3: 4})), ("items", lambda: iter({1: 2}.items())), ("bytes", lambda: iter(b"ab"))]
def check():
    for name, make in MAKERS:
        it = make()
        assert_eq(X(1) in it, True)
        first = L[:]; L.clear()
        assert_eq(len(first), 1)
        rest = list(it)
        assert_eq(X(0) in make(), False)
        assert_eq(L, list(make())); L.clear()
        assert_eq(X(0) not in make(), True); L.clear()
        assert_eq(first + rest, list(make()))
        try: Bad() in make()
        except KeyError: pass
        else: raise AssertionError(name)
    assert_eq(X(1) in iter({5}), True)
    assert_eq(L, [5]); L.clear()
check()
def local():
    check()
local()
