# spec: PLS-315 26.1, 26.3, 26.4
# description: Building a set, frozenset or dict, updating one, or taking a
# set operation from an iterator over a dict, set or view (forward or
# reversed, alone or inside zip) or from an items view calls each element's
# Python __hash__ (and __eq__ on a collision) in the running program, while
# copying an exact dict or set reuses its stored hashes.
from harness import *

log = []
class K:
    def __init__(self, n): self.n = n
    def __eq__(self, other): log.append(self.n); return isinstance(other, K) and other.n == self.n
    def __hash__(self): log.append("h"); return self.n % 2
    def __repr__(self): return f"K{self.n}"

def run(f):
    log.clear()
    r = f()
    return r if isinstance(r, (int, bool)) else sorted(map(repr, r)), log[:]

d = {K(1): 1, K(2): 2}
s = {K(1), K(2)}
log.clear()
assert_eq([run(lambda: set(iter(d.keys()))),
           run(lambda: frozenset(iter(s))),
           run(lambda: set(reversed(d.keys()))),
           run(lambda: dict.fromkeys(iter(s))),
           run(lambda: dict(d.items())),
           run(lambda: dict(reversed(d.items()))),
           run(lambda: set(zip(d.keys()))),
           run(lambda: {K(3)}.union(iter(d))),
           run(lambda: len({K(3)}.intersection(iter(d)))),
           run(lambda: (lambda t: (t.update(iter(d.keys())), t)[1])({K(4)})),
           run(lambda: set(d)),
           run(lambda: frozenset(s))],
          [(['K1', 'K2'], ['h', 'h']),
           (['K1', 'K2'], ['h', 'h']),
           (['K1', 'K2'], ['h', 'h']),
           (['K1', 'K2'], ['h', 'h']),
           (['K1', 'K2'], ['h', 'h']),
           (['K1', 'K2'], ['h', 'h']),
           (["(K1,)", "(K2,)"], ['h', 'h']),
           (['K1', 'K2', 'K3'], ['h', 'h', 3, 'h']),
           (0, ['h', 'h', 3, 'h']),
           (['K1', 'K2', 'K4'], ['h', 'h', 'h', 4]),
           (['K1', 'K2'], []),
           (['K1', 'K2'], [])])
