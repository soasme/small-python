# spec: PLS-315 19.3.26, 25.5.3
# description: min() and max() of tuples or lists whose items reach a Python
# __eq__, __lt__ or __gt__, given as a list, a tuple, several arguments, an
# iterator, a dict's items or as keys (a builtin key too), compare each
# with the best so far by SequenceCompare: __eq__ on each pair of items
# until one differs, then the ordering method on it, whose result's __bool__
# decides; an error raised in a comparison propagates. Plain tuples compare
# as before.
from harness import *
log = []
class V:
    def __init__(self, v): self.v = v
    def __hash__(self): return self.v
    def __eq__(self, o):
        log.append(("eq", self.v, o.v))
        return self.v == o.v
    def __lt__(self, o):
        log.append(("lt", self.v, o.v))
        if self.v < 0: raise ValueError(self.v)
        return self.v < o.v
    def __gt__(self, o):
        log.append(("gt", self.v, o.v))
        return self.v > o.v
class B:
    def __init__(self, t): self.t = t
    def __bool__(self):
        log.append(("bool", self.t))
        return self.t
class W(V):
    def __gt__(self, o): return B(self.v > o.v)

def run(f):
    log.clear()
    return f(), list(log)

def check():
    a, b, c = (1, V(4)), (1, V(9)), (1, V(4))
    steps = [("eq", 9, 4), ("gt", 9, 4), ("eq", 4, 9), ("gt", 4, 9)]
    for f in (lambda: max([a, b, c]), lambda: max((a, b, c)), lambda: max(a, b, c), lambda: max(iter([a, b, c]))):
        assert_eq(run(f), (b, steps))
    assert_eq(run(lambda: min([a, b, c], default=0)), (a, [("eq", 9, 4), ("lt", 9, 4), ("eq", 4, 4)]))
    assert_eq(run(lambda: max({V(1): V(2), V(3): V(4)}.items()))[1], [("eq", 3, 1), ("gt", 3, 1)])
    assert_eq(run(lambda: max([[1, [V(2)]], [1, [V(5)]]])), ([1, [V(5)]], [("eq", 5, 2), ("eq", 5, 2), ("gt", 5, 2)]))
    log.clear()
    assert_raises(ValueError, min, [(V(1),), (V(-1),)])
    assert_raises(ValueError, min, iter([(V(1),), (V(-1),)]))
    best, steps = run(lambda: max([(W(1),), (W(3),), (W(2),)]))
    assert_eq((best[0].v, steps), (3, [("eq", 3, 1), ("bool", True), ("eq", 2, 3), ("bool", False)]))
    assert_eq(run(lambda: min([3, 1, 2], key=lambda x: (0, V(x)))), (1, [("eq", 1, 3), ("lt", 1, 3), ("eq", 2, 1), ("lt", 2, 1)]))
    assert_eq(run(lambda: max(iter([3, 1]), key=lambda x: (V(x),))), (3, [("eq", 1, 3), ("gt", 1, 3)]))
    assert_eq(run(lambda: max(iter([[V(1)], [V(3)], [V(2)]]), key=tuple)[0].v), (3, [("eq", 3, 1), ("gt", 3, 1), ("eq", 2, 3), ("gt", 2, 3)]))
    assert_eq((max([(1, 2), (1, 3)]), min((2, "a"), (2, "b")), max([a])), ((1, 3), (2, "a"), a))

check()
def nested():
    check()
nested()
