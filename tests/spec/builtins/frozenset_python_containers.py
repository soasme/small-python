# spec: PLS-315 25.5, 26.1, 26.3, 26.4
# description: Sequence search and membership (also through reversed() and dict values), dictionary equality, set and dict construction, explicit subscript methods, and dictionary views compare frozensets of elements with a Python __eq__ by calling those methods in the running program.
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

items = [keys(1), keys(2, 3), keys(1)]
assert_eq([items.index(keys(3, 2)), items.count(keys(1)), tuple(items).index(keys(1), 1), items.count(keys(9))], [1, 2, 2, 0])
assert_raises(ValueError, lambda: items.index(keys(9)))
items.remove(keys(1))
assert_eq(len(items), 2)
assert_eq([keys(2, 3) in items, keys(9) in tuple(items), keys(1) not in items, keys(1) in iter([0, keys(1)])], [True, False, False, True])

assert_eq([{keys(1): 1} == {keys(1): 1}, {keys(1): 1} != {keys(2): 1}, {keys(1): 1, 2: 3} == {2: 3, keys(1): 2}], [True, True, False])
assert_eq([frozendict({keys(1): 1}) == {keys(1): 1}, [{keys(1): 1}] == [{keys(1): 1}]], [True, True])

assert_eq([len(set([keys(1), keys(1), keys(2)])), len(frozenset([keys(1), keys(1)])), len(set(iter([keys(1), keys(1)])))], [2, 1, 1])
assert_eq([dict([(keys(1), 1), (keys(1), 2)]), dict.fromkeys((keys(1), keys(2), keys(1)), 0)], [{keys(1): 2}, {keys(1): 0, keys(2): 0}])
assert_eq([dict(zip([keys(1), keys(1)], [1, 2])), len({keys(1)}.union([keys(1)])), len({keys(1)}.difference([keys(1)]))], [{keys(1): 2}, 1, 0])
table = {keys(1): 0}
table.update({keys(1): 2})
assert_eq([table, table.__getitem__(keys(1)), table.__contains__(keys(1))], [{keys(1): 2}, 2, True])

assert_eq([len(table.keys() & [keys(1)]), keys(1) in table.keys(), len(table.keys() - [keys(1)]), len(table.items() & [(keys(1), 2)])], [1, True, 0, 1])
assert_eq([keys(1) in reversed([0, keys(1)]), keys(1) in {0: keys(1)}.values(), keys(9) in {0: keys(1)}.values()], [True, True, False])
assert_eq([(Key(1),) in reversed([(Key(1),)]), (Key(1),) in {0: (Key(1),)}.values()], [True, True])
table = {keys(1): 0, (Key(2),): 0}
table.__setitem__(keys(1), 1)
dict.__setitem__(table, (Key(2),), 2)
assert_eq(list(table.values()), [1, 2])
table.__delitem__(keys(1))
dict.__delitem__(table, (Key(2),))
assert_eq(table, {})
assert calls, calls
