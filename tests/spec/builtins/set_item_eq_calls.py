# spec: PLS-315 26.3.1, 26.3.2
# description: add, remove and discard of a plain key on a set, or a set
# subclass, holding an element of the same hash whose class defines a
# Python __eq__ call that __eq__ to find the element: as a bound method,
# through set.add(s, x), in map(); add keeps the present element, remove of
# an absent key raises KeyError, an error from __eq__ propagates and leaves
# the set unchanged.
from harness import *
log = []
class E:
    def __init__(self, v): self.v = v
    def __hash__(self): return hash(self.v)
    def __eq__(self, other):
        log.append(getattr(other, "v", other))
        if other == "bad": raise LookupError("eq")
        return getattr(other, "v", other) == self.v
class Bad(str):
    __hash__ = str.__hash__
class S(set):
    pass

def values(s):
    return sorted(getattr(e, "v", e) for e in s)

def check():
    for kind in (set, S):
        log.clear()
        s = kind(map(E, [0, 1, 2]))
        s.remove(2)
        s.discard(1)
        s.add(0)
        set.add(s, 7)
        set.discard(s, 0)
        list(map(s.add, [7, 8]))
        assert_eq(values(s), [7, 8])
        assert_eq(log, [2, 1, 0, 0])
        assert_raises(KeyError, s.remove, 9)
        bad = kind([E("bad")])
        assert_raises(LookupError, bad.discard, Bad("bad"))
        assert_eq(len(bad), 1)

check()
def nested():
    check()
nested()
