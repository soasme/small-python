# spec: PLS-315 26.3
# description: set methods given several arguments, some sets or dicts and
# some other iterables, run each element's Python __hash__ and __eq__ in the
# running program; set arguments (and dict arguments of union and update)
# lend their stored hashes, other iterables' elements are hashed. Each
# argument is taken in turn, as the one-argument method on the result so far,
# so a later non-iterable raises after the earlier ones were applied and a
# later string, range or bytes object adds its elements.
from harness import *

log = []
class K:
    def __init__(self, n): self.n = n
    def __eq__(self, other): log.append(self.n); return isinstance(other, K) and other.n == self.n
    def __hash__(self): log.append("h"); return self.n % 2
    def __repr__(self): return f"K{self.n}"

def run(f):
    global s
    s = {K(1), K(2)}
    log.clear()
    r = f()
    return (sorted(x.n for x in r) if isinstance(r, (set, frozenset)) else None), sorted(log, key=str), sorted(x.n for x in s)

assert_eq([run(lambda: s.intersection([K(1)], {K(1)})),
           run(lambda: s.union([K(5)], {K(1)})),
           run(lambda: s.difference([K(5)], {K(1)})),
           run(lambda: s.intersection_update([K(1)], {K(1)})),
           run(lambda: s.difference_update([K(5)], {K(1)})),
           run(lambda: s.update([K(5)], {K(3)})),
           run(lambda: s.intersection([K(1)], {K(1): 0})),
           run(lambda: s.union({K(1): 0}, [K(5)])),
           run(lambda: s.update([K(5)], {K(3): 0})),
           run(lambda: s.difference({K(1): 0}, [K(2)])),
           run(lambda: s.difference_update({K(1): 0}, [K(5)])),
           run(lambda: s.union(iter({K(7)}), [K(5)])),
           run(lambda: frozenset(s).intersection(iter([K(1)]), {K(2): 0}))],
          [([1], [1, 1, 'h', 'h'], [1, 2]),
           ([1, 2, 5], [1, 1, 'h', 'h'], [1, 2]),
           ([2], [1, 1, 'h', 'h'], [1, 2]),
           (None, [1, 1, 'h', 'h'], [1]),
           (None, [1, 1, 'h', 'h'], [2]),
           (None, [1, 1, 5, 'h', 'h'], [1, 2, 3, 5]),
           ([1], [1, 1, 'h', 'h', 'h'], [1, 2]),
           ([1, 2, 5], [1, 1, 'h', 'h'], [1, 2]),
           (None, [1, 1, 5, 'h', 'h'], [1, 2, 3, 5]),
           ([], [1, 2, 'h', 'h'], [1, 2]),
           (None, [1, 'h', 'h', 'h'], [2]),
           ([1, 2, 5, 7], [1, 1, 7, 'h', 'h', 'h'], [1, 2]),
           ([], [1, 'h', 'h', 'h'], [1, 2])])

assert_eq([run(lambda: frozenset(s).difference({K(3): 0, K(1): 1}, [K(4)])),
           run(lambda: type(frozenset(s).union([K(5)], {K(1)}))),
           run(lambda: set.union(s, [K(5)], {K(1)}))],
          [([2], [1, 2, 3, 3, 'h', 'h', 'h'], [1, 2]),
           (None, [1, 1, 'h', 'h'], [1, 2]),
           ([1, 2, 5], [1, 1, 'h', 'h'], [1, 2])])

def fails(f):
    try:
        f()
    except TypeError as e:
        return str(e), sorted(log, key=str), sorted(x.n if isinstance(x, K) else x for x in s)

log.clear()
s = {K(1)}
assert_eq(fails(lambda: s.update([K(5)], 5, [K(7)])), ("'int' object is not iterable", [1, 'h', 'h'], [1, 5]))
s = {K(1)}
assert_eq(fails(lambda: s.intersection([K(1)], {K(1)}, 5))[0], "'int' object is not iterable")
s = {K(1)}
s.update([K(5)], "ab", range(2), b"x")
assert_eq(sorted(map(repr, s)), ["'a'", "'b'", '0', '1', '120', 'K1', 'K5'])

def plain(f):
    global s
    s = {K(1)}
    log.clear()
    r = f()
    return (len(r) if isinstance(r, (set, frozenset)) else r), log[:], len(s)

assert_eq([plain(lambda: s.update(range(2))),
           plain(lambda: s.update(iter([1]))),
           plain(lambda: s.intersection(range(3))),
           plain(lambda: s.symmetric_difference(range(2))),
           plain(lambda: s.isdisjoint(range(2))),
           plain(lambda: s.difference("ab"))],
          [(None, [1], 3), (None, [1], 2), (0, [1], 1), (3, [1, 1], 1), (True, [1], 1), (1, [], 1)])
