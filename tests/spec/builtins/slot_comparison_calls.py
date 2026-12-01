# spec: PLS-315 7.2.4, 26.1, 23.1
# description: Comparison methods that __slots__ members hold are read
# through the members and called without the instance wherever builtins
# compare: list and tuple searches and equality, ordering of lists,
# sorted(), min() and max(), dict, set and keys-view lookups, a values
# view's in and iter() with a sentinel; a held bound method keeps its own
# self, and the callee's exception propagates.
from harness import *

log = []

class K:
    __slots__ = ('__eq__', '__lt__', '__hash__', 'v')

class Owner:
    def eq(self, o):
        for _ in range(2): pass
        log.append(("owner", type(self).__name__))
        return True

def mk(v, fail=False):
    k = K(); k.v = v
    def eq(o):
        for _ in range(2): pass
        log.append(("eq", v))
        if fail: raise KeyError(v)
        return isinstance(o, K) and o.v == v
    def lt(o):
        log.append(("lt", v))
        return v < o.v
    k.__eq__ = eq; k.__lt__ = lt; k.__hash__ = lambda: hash(v)
    return k

def shown(f):
    del log[:]
    try: return f(), log[:]
    except KeyError as e: return "KeyError", str(e), log[:]

def main():
    a, b, c = mk(1), mk(2), mk(1)
    held = mk(3); held.__eq__ = Owner().eq
    bad = mk(4, True)
    return [shown(lambda: [a, b].count(c)), shown(lambda: [a, b].index(c)), shown(lambda: c in [a, b]), shown(lambda: c in (b, a)),
            shown(lambda: [a, b].remove(c)), shown(lambda: [a] == [c]), shown(lambda: (a,) == (c,)), shown(lambda: {a: 1}[c]),
            shown(lambda: c in {a}), shown(lambda: [x.v for x in sorted([b, a])]), shown(lambda: min(b, a).v), shown(lambda: max([a, b]).v),
            shown(lambda: list(iter(iter([b, a]).__next__, c)) and 1), shown(lambda: c in {0: a}.values()), shown(lambda: [b] < [a]),
            shown(lambda: c in {a: 1}.keys()), shown(lambda: [held].count(5)), shown(lambda: [bad].count(5))]

assert_eq(main(), [(1, [('eq', 1), ('eq', 2)]), (0, [('eq', 1)]), (True, [('eq', 1)]), (True, [('eq', 2), ('eq', 1)]), (None, [('eq', 1)]), (True, [('eq', 1)]), (True, [('eq', 1)]), (1, [('eq', 1)]), (True, [('eq', 1)]), ([1, 2], [('lt', 1)]), (1, [('lt', 1)]), (2, [('lt', 1)]), (1, [('eq', 1), ('eq', 1)]), (True, [('eq', 1)]), (False, [('eq', 2), ('lt', 2)]), (True, [('eq', 1)]), (1, [('owner', 'Owner')]), ('KeyError', '4', [('eq', 4)])])
