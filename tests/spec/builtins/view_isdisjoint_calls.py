# spec: PLS-315 26.4
# description: A keys or items view's isdisjoint walks its argument (a
# generator, a Python iterator, any iterable), or the view when the argument
# is a longer set or set-like view, and tests each element for membership in
# the other, calling Python __hash__ and __eq__ and stopping at the first
# element found; bound, stored, and unbound (method descriptor) calls agree.
from harness import *

log = []
class K:
    def __init__(self, n): self.n = n
    def __eq__(self, other): log.append(self.n); return isinstance(other, K) and other.n == self.n
    def __hash__(self): log.append("h"); return self.n % 2
class S(set):
    def __iter__(self): log.append("iter"); return set.__iter__(self)
class It:
    def __init__(self, *v): self.v = list(v)
    def __iter__(self): log.append("it"); return self
    def __next__(self):
        if not self.v: raise StopIteration
        return self.v.pop(0)
def gen(*v):
    try:
        yield from v
    finally:
        log.append("closed")

def run(f):
    log.clear()
    try: r = f()
    except Exception as e: r = (type(e).__name__, str(e))
    return r, log[:]

d = {K(1): 1, K(2): 2}
keys, items = d.keys(), d.items()
assert_eq([run(lambda: keys.isdisjoint(gen(4, K(3), K(1), K(5)))),
           run(lambda: keys.isdisjoint(It(K(4), K(6)))),
           run(lambda: items.isdisjoint([(K(4), 2), (K(2), 3), (K(2), 2)])),
           run(lambda: keys.isdisjoint(S({0, 6, 8}))),
           run(lambda: keys.isdisjoint(S({0}))),
           run(lambda: {K(7): 0}.keys().isdisjoint(keys)),
           run(lambda: (lambda f: f([K(2)]))(keys.isdisjoint)),
           run(lambda: type(keys).isdisjoint(keys, gen(K(2)))),
           run(lambda: type(items).isdisjoint(items, [(K(1), 1)])),
           run(lambda: keys.isdisjoint([[1]])),
           run(lambda: keys.isdisjoint(5)),
           run(lambda: {}.items().isdisjoint(gen(1)))],
          [(False, ['h', 1, 'h', 1, 'closed']),
           (True, ['it', 'h', 2, 'h', 2]),
           (False, ['h', 2, 'h', 2, 'h', 2]),
           (True, ['h', 'h', 2]),
           (True, ['iter', 2]),
           (True, ['h', 'h', 1]),
           (False, ['h', 2]),
           (False, ['h', 2, 'closed']),
           (False, ['h', 1]),
           (('TypeError', "cannot use 'list' as a dict key (unhashable type: 'list')"), []),
           (('TypeError', "'int' object is not iterable"), []),
           (True, ['closed'])])
