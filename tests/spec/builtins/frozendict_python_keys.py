# spec: PLS-315 26.1.2, 26.2
# description: A frozendict whose keys hash and compare in Python is built from pairs keeping each value, looked up by get and __getitem__, and joined by | in either order, calling __hash__ and __eq__ in the running program.
from harness import *

class Key:
    def __init__(self, n):
        self.n = n
    def __hash__(self):
        return 1
    def __eq__(self, other):
        return isinstance(other, Key) and other.n == self.n

one, two = Key(1), Key(2)
built = frozendict([(one, "a"), (2, "b"), (two, "c")])
assert_eq(list(built.values()), ["a", "b", "c"])
assert_eq(list(frozendict([(one, 5), (Key(1), 6)]).values()), [6])
assert_eq([built.get(Key(2)), built.get(1), built.__getitem__(Key(1)), frozendict.__getitem__(built, two)], ["c", None, "a", "c"])
assert_raises(KeyError, lambda: built.__getitem__(Key(3)))
joined = built | {Key(1): "z"}
assert_eq([type(joined), joined[one], len(joined)], [frozendict, "z", 3])
merged = {Key(2): "y"} | built
assert_eq([type(merged), merged[two]], [dict, "c"])
kept = built
kept |= {Key(2): "w"}
assert_eq([type(kept), kept[two], built[two], kept is built], [frozendict, "w", "c", False])
