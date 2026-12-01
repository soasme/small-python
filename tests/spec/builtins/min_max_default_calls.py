# spec: PLS-315 19.3.26
# description: min() and max() of a list or tuple given default compare its
# items by their Python __lt__ and __gt__, which may loop or raise, as
# without it, in item order; default is returned only for an empty
# iterable. Inside functions as at module level.
from harness import *
log = []
class H:
    def __init__(self, v): self.v = v
    def __lt__(self, o):
        for i in range(30): pass
        log.append(('lt', self.v, o.v)); return self.v < o.v
    def __gt__(self, o): log.append(('gt', self.v, o.v)); return self.v > o.v
class Bad:
    def __lt__(self, o): raise ValueError('lt')
    __gt__ = __lt__

def results():
    log.clear()
    out = [min([H(3), H(1), H(2)], default=0).v, max((H(3), H(5)), default=0).v, min([], default='d'), max((), default=None),
           max([H(1)], default=9).v]
    try: min([Bad(), Bad()], default=1)
    except ValueError as e: out.append(str(e))
    return out + [list(log)]

expected = [1, 5, 'd', None, 1, 'lt', [('lt', 1, 3), ('lt', 2, 1), ('gt', 5, 3)]]
assert_eq(results(), expected)
log.clear()
assert_eq(max([H(2), H(4)], default=0).v, 4)
assert_eq(log, [('gt', 4, 2)])
