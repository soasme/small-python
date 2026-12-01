# spec: PLS-315 26.4, 26.3.2
# description: A dict view's |, - and ^ make a set of the left operand, an
# exact dict's keys reused with their hashes, then update it with the right
# operand by update, difference_update or symmetric_difference_update; &
# is a larger exact set's intersection, or else tests each item of the
# smaller operand in the view, then adds it. Python __hash__ and __eq__
# methods run in that order, also in a generator suspended between them;
# their exceptions propagate.
from harness import *

log = []

class H:
    def __init__(self, v, fail=None): self.v, self.fail = v, fail
    def __hash__(self):
        for _ in range(2): pass
        log.append(("h", self.v))
        if self.fail == "hash": raise KeyError("h")
        return hash(self.v)
    def __eq__(self, other):
        log.append(("e", self.v))
        if self.fail == "eq": raise KeyError("e")
        return isinstance(other, H) and other.v == self.v
    def __repr__(self): return f"H{self.v}"

class D(dict):
    pass

def shown(f):
    del log[:]
    try: result = f()
    except Exception as e: return type(e).__name__, str(e), log[:]
    return sorted(map(repr, result)), log[:]

def gen(d, other):
    yield 0
    yield d.keys() - other
    yield d.items() ^ other

def main():
    a, b = H(1), H(2)
    d = {a: 1, b: 2}
    log.clear()
    s = {H(2)}
    t = {(a, 1)}
    out = [shown(lambda: d.keys() | s), shown(lambda: d.keys() - s), shown(lambda: d.keys() ^ s),
           shown(lambda: s | d.keys()), shown(lambda: s - d.keys()), shown(lambda: frozenset(s) ^ d.keys()),
           shown(lambda: D(d).keys() | set()), shown(lambda: d.items() - t), shown(lambda: d.items() | d.keys()),
           shown(lambda: {1: H(3)}.items() | set())]
    u = set()
    def inplace():
        nonlocal u
        u |= d.keys()
        u -= {a: 0}.keys()
        return u
    out.append(shown(inplace))
    g = gen(d, s)
    next(g)
    out.append(shown(lambda: next(g)))
    out.append(shown(lambda: next(g)))
    out.append(shown(lambda: {H(5, "hash"): 0}.items() | set()))
    out.append(shown(lambda: d.keys() - {H(1, "eq")}))
    big = {H(1), H(2), H(3)}
    log.clear()
    out += [shown(lambda: d.keys() & s), shown(lambda: s & d.keys()), shown(lambda: big & d.keys()),
            shown(lambda: d.items() & t), shown(lambda: {H(2): 2}.keys() & d.keys()), shown(lambda: d.keys() & {H(2): 2}.items()),
            shown(lambda: d.keys() & {H(2, "eq")})]
    k = H(4)
    keys = {k: 0}.keys()
    k.fail = "hash"
    out.append(shown(lambda: d.keys() ^ keys))
    return out

expected = [(['H1', 'H2'], [('e', 2)]),
            (['H1'], [('e', 2)]),
            (['H1'], [('e', 2)]),
            (['H1', 'H2'], [('h', 1), ('h', 2), ('e', 2)]),
            ([], [('h', 1), ('h', 2), ('e', 2)]),
            (['H1'], [('h', 1), ('h', 2), ('e', 2)]),
            (['H1', 'H2'], [('h', 1), ('h', 2)]),
            (['(H2, 2)'], [('h', 1), ('h', 2)]),
            (['(H1, 1)', '(H2, 2)', 'H1', 'H2'], [('h', 1), ('h', 2), ('h', 1), ('h', 2)]),
            (['(1, H3)'], [('h', 3)]),
            (['H2'], [('h', 1), ('h', 2), ('h', 1), ('h', 1)]),
            (['H1'], [('e', 2)]),
            (['(H1, 1)', '(H2, 2)', 'H2'], [('h', 1), ('h', 2)]),
            ('KeyError', "'h'", [('h', 5)]),
            (['H2'], [('h', 1), ('e', 1)]),
            (['H2'], [('h', 2), ('e', 2), ('h', 2)]),
            (['H2'], [('h', 2), ('e', 2), ('h', 2)]),
            (['H1', 'H2'], [('h', 1), ('e', 1), ('h', 2), ('e', 2)]),
            (['(H1, 1)'], [('h', 1)]),
            (['H2'], [('h', 2), ('h', 2), ('e', 2), ('h', 2)]),
            ([], [('h', 2), ('h', 2)]),
            (['H2'], [('h', 2), ('h', 2), ('e', 2), ('h', 2)]),
            ('KeyError', "'h'", [('h', 4)])]

assert_eq(main(), expected)
