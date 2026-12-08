# spec: PLS-315 7.7.1, 7.7.6, 7.3.2, 10.3
# description: an object without __iter__ iterates through __getitem__
# found by LookupInMRO, so a staticmethod or a classmethod __getitem__
# is called with the index alone (and the class) by every iteration
# form, until IndexError ends it.
from harness import *
log = []
def g(*a):
    log.append(a[-1])
    if a[-1] > 2: raise IndexError
    return a[-1] * 10
class St:
    __getitem__ = staticmethod(g)
class Cm:
    __getitem__ = classmethod(lambda c, i: g(c.__name__, i))
class Ln(St):
    def __len__(self): return 3
class K:
    def keys(self): return ["a", "b"]
    __getitem__ = staticmethod(lambda k: k * 2)
def run(f):
    try: r = f()
    except Exception as e: r = type(e).__name__
    taken = list(log); log.clear()
    return r, taken
def check():
    every = [0, 1, 2, 3]
    for k in (St, Cm):
        o = k()
        assert_eq(run(lambda: list(iter(o))), ([0, 10, 20], every))
        assert_eq(run(lambda: next(iter(o))), (0, [0]))
        assert_eq(run(lambda: [x for x in o]), ([0, 10, 20], every))
        assert_eq(run(lambda: 20 in o), (True, [0, 1, 2]))
        assert_eq(run(lambda: dict.fromkeys(o)), ({0: None, 10: None, 20: None}, every))
        assert_eq(run(lambda: list(zip(o, o))), ([(0, 0), (10, 10), (20, 20)], [0, 0, 1, 1, 2, 2, 3]))
        assert_eq(run(lambda: int.from_bytes(o)), (2580, every))
        assert_eq(run(lambda: sorted(o, reverse=True)), ([20, 10, 0], every))
        assert_eq(run(lambda: tuple(o)), ((0, 10, 20), every))
        assert_eq(run(lambda: max(o)), (20, every))
    assert_eq(run(lambda: list(reversed(Ln()))), ([20, 10, 0], [2, 1, 0]))
    assert_eq(dict(K()), {'a': 'aa', 'b': 'bb'})
    assert_eq({**K()}, {'a': 'aa', 'b': 'bb'})
check()
def local():
    check()
local()
