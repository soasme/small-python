# spec: PLS-315 26.4
# description: A dict keys or items view's &, |, - and ^ with an iterable
# that is neither a set nor a view, on either side, iterate it, hashing and
# comparing its items by their Python __hash__ and __eq__ methods in order
# (a generator's steps between them), a dict on the left giving its keys,
# also in place; a non-iterable operand's TypeError, a class's included,
# and a raising __hash__ or generator propagate.
from harness import *

log = []

class H:
    def __init__(self, v, fail=False): self.v, self.fail = v, fail
    def __hash__(self):
        for _ in range(2): pass
        log.append(("h", self.v))
        if self.fail: raise KeyError("h")
        return hash(self.v)
    def __eq__(self, other):
        log.append(("e", self.v))
        return isinstance(other, H) and other.v == self.v
    def __repr__(self): return f"H{self.v}"

def gen(*items):
    for item in items:
        log.append(("g", item.v if isinstance(item, H) else item))
        yield item

def ior(v, x):
    v |= x
    return v

def ixor(v, x):
    v ^= x
    return v

def failing():
    yield H(1)
    raise ValueError("g")

def shown(f):
    del log[:]
    try: r = f()
    except Exception as e: return type(e).__name__, str(e), log[:]
    return sorted(map(repr, r)), log[:]

def main():
    a = H(1)
    d = {a: 0, H(2): 0}
    return [shown(lambda: d.keys() | [H(1), 3]), shown(lambda: d.keys() - [H(1)]), shown(lambda: [H(1), 3] - d.keys()),
            shown(lambda: d.keys() ^ (H(1), 4)), shown(lambda: d.keys() & [H(1), 4]), shown(lambda: (H(2),) & d.keys()),
            shown(lambda: d.keys() & gen(H(1), 4, H(2))), shown(lambda: d.keys() | gen(H(1), 3)),
            shown(lambda: {1: a}.items() - [(1, H(1))]), shown(lambda: d.keys() & [H(5, True)]),
            shown(lambda: d.keys() | 5), shown(lambda: 5 - d.keys()), shown(lambda: {3: 4} | {1: 2}.items()),
            shown(lambda: ior(d.keys(), [H(1), 3])), shown(lambda: ixor([H(2)], d.keys())), shown(lambda: ior(d.keys(), {H(2)})),
            shown(lambda: d.keys() & failing()), shown(lambda: int | d.keys())]

assert_eq(main(), [(['3', 'H1', 'H2'], [('h', 1), ('e', 1)]),
                   (['H2'], [('h', 1), ('e', 1)]),
                   (['3'], [('h', 1), ('h', 1), ('e', 1), ('h', 2)]),
                   (['4', 'H2'], [('h', 1), ('e', 1)]),
                   (['H1'], [('h', 1), ('e', 1), ('h', 1)]),
                   (['H2'], [('h', 2), ('e', 2), ('h', 2)]),
                   (['H1', 'H2'], [('g', 1), ('h', 1), ('e', 1), ('h', 1), ('g', 4), ('g', 2), ('h', 2), ('e', 2), ('h', 2)]),
                   (['3', 'H1', 'H2'], [('g', 1), ('h', 1), ('e', 1), ('g', 3)]),
                   ([], [('h', 1), ('h', 1), ('e', 1)]),
                   ('KeyError', "'h'", [('h', 5)]),
                   ('TypeError', "'int' object is not iterable", []),
                   ('TypeError', "'int' object is not iterable", []),
                   (['(1, 2)', '3'], []),
                   (['3', 'H1', 'H2'], [('h', 1), ('e', 1)]),
                   (['H1'], [('h', 2), ('h', 1), ('h', 2), ('e', 2)]),
                   (['H1', 'H2'], [('h', 2), ('e', 2)]),
                   ('ValueError', 'g', [('h', 1), ('e', 1), ('h', 1)]),
                   ('TypeError', "'type' object is not iterable", [])])
