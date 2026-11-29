# spec: PLS-315 25.5.3, 7.2.5
# description: == and != of two lists or tuples compare their items in
# order: a pair of sets, equal or not, decides by its items before an
# instance's Python __eq__ further on is called, which then is, once per
# comparison, with the pair as given. Inside functions as at module level.
from harness import *

log = []

class E:
    def __init__(self, v): self.v = v
    def __eq__(self, other):
        for _ in (): pass
        log.append(self.v)
        return isinstance(other, E) and other.v == self.v

def compared():
    out = []
    for a, b in [([set(), E(1)], [set(), E(1)]), ([{1}, E(2)], [{2}, E(2)]), ((frozenset({3}), E(3)), (frozenset({3}), E(4))),
                 ([[1], {5}, E(5)], [[1], {5}, E(5)])]:
        del log[:]
        out.append((a == b, a != b, list(log)))
    return out

expected = [(True, False, [1, 1]), (False, True, []), (False, True, [3, 3]), (True, False, [5, 5])]

def main():
    return compared()

assert_eq(main(), expected)
assert_eq(compared(), expected)
