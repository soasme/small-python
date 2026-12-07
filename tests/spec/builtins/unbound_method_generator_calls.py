# spec: PLS-315 25.1.1, 25.5.4, 26.1.1, 26.3.1, 23.1.5
# description: a builtin method reached through its class and given a
# generator as its iterable runs the generator's body as it consumes it,
# in order: list.extend, list.__iadd__, str.join, list.__init__,
# set.__init__ and dict.__init__ through the class, dict.__init__ bound;
# __init__ of list and set replace the contents, of dict merges; each
# returns as its bound form does; an error from the generator propagates
# after the items before it were taken. set.__init__ through the class
# hashes and compares items, tuples of them too, by their Python methods.
from harness import *
log = []
def gen(*items):
    for item in items:
        log.append(item)
        yield item
def failing():
    yield "a"
    raise KeyError("k")
calls = []
class Hashed:
    def __init__(self, v): self.v = v
    def __hash__(self):
        calls.append("hash")
        return self.v
    def __eq__(self, other):
        calls.append("eq")
        return self.v == other.v
class L(list): pass
class D(dict): pass

def check():
    log.clear()
    l = [0]
    assert_eq(list.extend(l, gen(1, 2)), None)
    r = list.__iadd__(l, gen(3))
    assert_eq((r is l, l), (True, [0, 1, 2, 3]))
    assert_eq(str.join("-", gen("x", "y")), "x-y")
    assert_eq(list.__init__(l, gen(4)), None)
    assert_eq(l, [4])
    s = {0}
    assert_eq(set.__init__(s, gen(5, 5)), None)
    assert_eq(s, {5})
    d = {"z": 0}
    assert_eq(dict.__init__(d, gen(("a", 1))), None)
    assert_eq(d.__init__(gen(("b", 2))), None)
    assert_eq(d, {"z": 0, "a": 1, "b": 2})
    sub = L([9])
    r = list.__iadd__(sub, gen(6))
    assert_eq((r is sub, type(r), sub), (True, L, [9, 6]))
    ds = D()
    dict.__init__(ds, gen(("c", 3)))
    assert_eq(ds, {"c": 3})
    assert_eq(log, [1, 2, 3, "x", "y", 4, 5, 5, ("a", 1), ("b", 2), 6, ("c", 3)])
    l = []
    assert_raises(KeyError, list.extend, l, failing())
    assert_eq(l, ["a"])
    assert_raises(KeyError, list.__iadd__, l, failing())
    assert_eq(l, ["a", "a"])
    assert_raises(TypeError, dict.__init__, d, gen(1))
    hashed = [(Hashed(1), 0), (Hashed(1), 0)]
    s = {0}
    set.__init__(s, dict(enumerate(hashed)).values())
    assert_eq(len(s), 1)
    set.__init__(s, [Hashed(2), Hashed(2)])
    assert_eq((len(s), calls), (1, ["hash", "hash", "eq", "hash", "hash", "eq"]))
    calls.clear()

check()
def nested():
    check()
nested()
