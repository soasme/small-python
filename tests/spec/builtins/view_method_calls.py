# spec: PLS-315 26.4, 26.3.2
# description: A dict view's set-operator methods, called directly, build
# their set as the operators do, with a reflected method's argument as the
# left operand, and consult none of the argument's methods: hashes and
# comparisons come in that order, and an unhashable element raises.
from harness import *

log = []

class K:
    def __init__(self, v): self.v = v
    def __hash__(self):
        for _ in range(2): pass
        log.append("h")
        return hash(self.v)
    def __eq__(self, o):
        log.append("e")
        return isinstance(o, K) and o.v == self.v

class R:
    def __ror__(self, o): return "ror"
    def __iter__(self): return iter([K(9)])

def shown(f):
    del log[:]
    try:
        r = f()
        return (sorted(x.v if isinstance(x, K) else x for x in r) if isinstance(r, set) else r), log[:]
    except TypeError as e:
        return "TypeError", str(e), log[:]

def main():
    d = {K(1): 0, K(2): 0}
    method = d.keys().__sub__
    return [shown(lambda: d.keys().__or__([K(3)])), shown(lambda: d.keys().__and__([K(1)])),
            shown(lambda: d.keys().__rsub__([K(1), K(5)])), shown(lambda: d.keys().__xor__({K(1)})),
            shown(lambda: [k.v for k, v in d.items().__and__([(K(1), 0)])]), shown(lambda: d.keys().__or__(R())),
            shown(lambda: d.keys().__or__(1)), shown(lambda: d.keys().__ror__({K(1): 1})),
            shown(lambda: d.keys().__sub__(iter([K(2)]))), shown(lambda: d.keys().__rxor__([K(7)])),
            shown(lambda: {1: 2}.items().__rand__([(1, 2), 3])), shown(lambda: d.keys().__rand__(5)),
            shown(lambda: method([K(1)])), shown(lambda: [len(s) for s in map(d.keys().__rxor__, [[K(1)], [K(4)]])]),
            shown(lambda: type(d.keys()).__or__(d.keys(), [K(8)])), shown(lambda: d.keys().__or__([[]]))]

assert_eq(main(), [([1, 2, 3], ['h']), ([1], ['h', 'e', 'h']), ([5], ['h', 'h', 'h', 'e', 'h']), ([2], ['h', 'e']), ([1], ['h', 'e', 'h']), ([1, 2, 9], ['h']), ('TypeError', "'int' object is not iterable", []), ([1, 2], ['h', 'h', 'e', 'h']), ([1], ['h', 'e']), ([1, 2, 7], ['h', 'h', 'h']), ([(1, 2)], []), ('TypeError', "'int' object is not iterable", []), ([2], ['h', 'e']), ([1, 3], ['h', 'h', 'h', 'e', 'h', 'h', 'h']), ([1, 2, 8], ['h']), ('TypeError', "cannot use 'list' as a set element (unhashable type: 'list')", [])])
