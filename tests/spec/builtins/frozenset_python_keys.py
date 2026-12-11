# spec: PLS-315 26.1, 26.3
# description: A frozenset of elements with a Python __eq__, alone, nested or inside a tuple, used as a dict key or set element, is found by subscripting, get, setdefault, pop, in, stores and deletes, and compared for set equality, calling the elements' __eq__ in the running program.
from harness import *

calls = []
class Key:
    def __init__(self, n):
        self.n = n
    def __eq__(self, other):
        calls.append(self.n)
        return isinstance(other, Key) and other.n == self.n
    def __hash__(self):
        return 1

def keys(*ns):
    return frozenset(Key(n) for n in ns)

stored, same, other = keys(1), keys(1), keys(2)
table = {stored: "a"}
assert_eq([table[same], table.get(same), table.get(other), same in table, other in table], ["a", "a", None, True, False])
assert_eq([same in {stored}, {stored} == {same}, {stored} == {other}], [True, True, False])
assert_eq([table.setdefault(same, "b"), table.pop(same), table], ["a", "a", {}])
assert_raises(KeyError, lambda: {stored: 1}[other])

table = {keys(1, 2, 3): "a", (keys(4),): "b", frozenset({keys(5)}): "c", frozenset({(Key(6),)}): "d"}
assert_eq([table.get(keys(3, 2, 1)), table.get(keys(1, 2, 4)), table.get((keys(4),)), table.get((keys(9),))], ["a", None, "b", None])
assert_eq([table.get(frozenset({keys(5)})), table[frozenset({(Key(6),)})], frozenset({keys(9)}) in table], ["c", "d", False])
for round in range(40):
    table[keys(2, 1, 3)] = round
    table[(keys(4),)] = -round
assert_eq([len(table), table[keys(1, 2, 3)], table[(keys(4),)]], [4, 39, -39])
del table[keys(3, 1, 2)]
assert_eq([len(table), keys(1, 2, 3) in table, len({keys(1, 2), keys(2, 1), (keys(3),), (keys(3),)})], [3, False, 2])
assert calls, calls
