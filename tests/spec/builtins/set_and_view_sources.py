# spec: PLS-315 19.3.34, 24.1.1, 26.3, 26.4
# description: bytes and bytearray built from a set, a dict, a view or an
# iterator over one call each element's Python __index__ in the running
# program, and sorted() over an items, keys or values view, an iterator over
# one or a set compares elements that reach a Python __lt__ the same way.
from harness import *

log = []
class K:
    def __init__(self, n): self.n = n
    def __eq__(self, other): log.append(self.n); return isinstance(other, K) and other.n == self.n
    def __hash__(self): return self.n % 2
    def __lt__(self, other): log.append("<"); return self.n < other.n
    def __index__(self): log.append("i"); return self.n
    def __repr__(self): return f"K{self.n}"

def run(f):
    log.clear()
    r = f()
    return r, log.count("i"), "<" in log

d = {K(2): K(2), K(1): K(1)}
s = {K(1), K(2)}
assert_eq([run(lambda: sorted(bytearray(s))),
           run(lambda: sorted(bytes(frozenset(s)))),
           run(lambda: bytes(d.keys())),
           run(lambda: bytearray(iter(d))),
           run(lambda: bytes(reversed(d.values()))),
           run(lambda: sorted(bytes(iter(s))))],
          [([1, 2], 2, False),
           ([1, 2], 2, False),
           (b'\x02\x01', 2, False),
           (bytearray(b'\x02\x01'), 2, False),
           (b'\x01\x02', 2, False),
           ([1, 2], 2, False)])
assert_eq([run(lambda: sorted(d.items())),
           run(lambda: sorted(d.items(), reverse=True)),
           run(lambda: sorted(iter(d.items()))),
           run(lambda: sorted(d.values())),
           run(lambda: sorted(reversed(d.keys()))),
           run(lambda: sorted(s))],
          [([(K(1), K(1)), (K(2), K(2))], 0, True),
           ([(K(2), K(2)), (K(1), K(1))], 0, True),
           ([(K(1), K(1)), (K(2), K(2))], 0, True),
           ([K(1), K(2)], 0, True),
           ([K(1), K(2)], 0, True),
           ([K(1), K(2)], 0, True)])
