# spec: PLS-315 19.3.26, 7.2.4
# description: min() and max() of a list or tuple iterator, a reversed
# list, a set, a frozenset, a dict or its keys or values view, with or
# without default, compare each item with the best so far by the item's
# Python __lt__ or __gt__, in iteration order, keeping the first best;
# an error a comparison raises propagates. Plain items compare as before.
from harness import *
log = []
class Item:
    def __init__(self, v): self.v = v
    def __hash__(self): return self.v
    def __lt__(self, other):
        log.append(("lt", self.v, other.v))
        if self.v < 0: raise ValueError(self.v)
        return self.v < other.v
    def __gt__(self, other):
        log.append(("gt", self.v, other.v))
        return self.v > other.v

def check():
    a, b, c = Item(4), Item(9), Item(4)
    for source, best in ((lambda: iter([a, b, c]), b), (lambda: iter((a, b, c)), b), (lambda: reversed([c, b, a]), b)):
        log.clear()
        assert_eq(max(source()), best)
        assert_eq(log, [("gt", 9, 4), ("gt", 4, 9)])
        assert_eq(min(source(), default=None), a)
    for source in ({a, b}, frozenset([a, b]), {a: 1, b: 2}, {a: 1, b: 2}.keys(), {1: a, 2: b}.values()):
        assert_eq((max(source), min(source), max(source, default=0)), (b, a, b))
    assert_eq(max(iter([]), default=c), c)
    assert_raises(ValueError, min, iter([a, Item(-1)]))
    assert_raises(ValueError, max, iter([]))
    assert_eq((max({3, 1, 2}), min({2: 0, 1: 0}), max(iter([2.5, 1])), min(range(3, 9)), max("ba")), (3, 1, 2.5, 3, "b"))

check()
def nested():
    check()
nested()
