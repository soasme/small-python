# spec: PLS-315 27.1.5, 27.1.4, 27.1.6, 27.1.8
# description: a filter by truth over a generator, inside enumerate, zip or
# map, takes the generator's items one at a time past each rejected one,
# its body running between them; items with a Python __bool__ are tested
# by it; an error from the generator propagates; strict zip still checks
# lengths; a yield from of the adapter gives the same items.
from harness import *
log = []
def gen(*xs):
    for x in xs:
        log.append(x)
        yield x
class T:
    def __init__(self, v): self.v = v
    def __bool__(self):
        log.append(("bool", self.v))
        return bool(self.v)
def boom():
    yield 0
    raise KeyError("k")
def yf(it):
    yield from it

def check():
    log.clear()
    assert_eq(list(enumerate(filter(None, gen(0, 0, 1, 0, 2)))), [(0, 1), (1, 2)])
    assert_eq(list(zip(filter(None, gen(0, 3)), filter(bool, gen(4, 0, 5)))), [(3, 4)])
    assert_eq(list(map(str, filter(None, gen(0, 6, 0)))), ["6"])
    assert_eq(list(yf(zip("ab", filter(None, gen(0, 7, 0, 8))))), [("a", 7), ("b", 8)])
    assert_eq([i for i, t in enumerate(filter(None, gen(T(0), T(9))))], [0])
    assert_eq([e for e in log if type(e) is int], [0, 0, 1, 0, 2, 0, 3, 4, 0, 6, 0, 0, 7, 0, 8])
    assert_eq([e for e in log if type(e) is tuple], [("bool", 0), ("bool", 9)])
    assert_raises(KeyError, list, enumerate(filter(None, boom())))
    assert_raises(ValueError, list, zip(filter(None, gen(0, 1)), "ab", strict=True))
    e = enumerate(filter(None, gen(0, 1, 0)))
    assert_eq((next(e), next(e, "end")), ((0, 1), "end"))

check()
def nested():
    check()
nested()
