# spec: PLS-315 7.3.2, 10.3, 14.2, 14.3, 14.7, 15.3
# description: an item assignment or deletion looks __setitem__ or
# __delitem__ up as a special method, so a descriptor's Python __get__ or
# a property gives the callable, read once per store, in plain, chained,
# unpacking, augmented and for-target stores and inside a generator; a
# getter's error propagates from the statement.
from harness import *
log = []
class D:
    def __init__(self, f): self.f = f
    def __get__(self, o, t):
        log.append("get")
        return lambda *a: self.f(o, *a)
class C:
    def __init__(self): self.d = {}
    __setitem__ = D(lambda s, k, v: (log.append(("set", k, v)), s.d.__setitem__(k, v)))
    __delitem__ = D(lambda s, k: (log.append(("del", k)), s.d.pop(k)))
    __getitem__ = D(lambda s, k: s.d[k])
class P:
    __setitem__ = property(lambda s: (lambda k, v: log.append(("pset", k, v))))
    __delitem__ = property(lambda s: (lambda k: log.append(("pdel", k))))
class Bad:
    __setitem__ = property(lambda s: 1 / 0)
    __delitem__ = property(lambda s: 1 / 0)
def run(f):
    try: r = f()
    except Exception as e: r = type(e).__name__
    taken = list(log); log.clear()
    return r, taken
def plain():
    c = C(); c[1] = 2; c[3] = 4; del c[1]; return c.d
def chained():
    c = C(); p = P(); c[0] = p[1] = c[2] = 5; del p[1]; return c.d
def unpack():
    c = C(); c[0], c[1] = 1, 2; [c[2], *c[3]] = [7, 8]; return c.d
def augmented():
    c = C(); c[0] = 1; c[0] += 5; return c.d
def loop():
    c = C()
    for c[0] in range(2): pass
    return c.d
def bad():
    b = Bad(); b[0] = 1
def bad_delete():
    b = Bad(); del b[0]
def gen():
    c = C(); c[0] = yield 1; return c.d
def sent():
    g = gen(); next(g)
    try: g.send(9)
    except StopIteration as e: return e.value
def check():
    assert_eq(run(plain), ({3: 4}, ['get', ('set', 1, 2), 'get', ('set', 3, 4), 'get', ('del', 1)]))
    assert_eq(run(chained), ({0: 5, 2: 5}, ['get', ('set', 0, 5), ('pset', 1, 5), 'get', ('set', 2, 5), ('pdel', 1)]))
    assert_eq(run(unpack), ({0: 1, 1: 2, 2: 7, 3: [8]}, ['get', ('set', 0, 1), 'get', ('set', 1, 2), 'get', ('set', 2, 7), 'get', ('set', 3, [8])]))
    assert_eq(run(augmented), ({0: 6}, ['get', ('set', 0, 1), 'get', 'get', ('set', 0, 6)]))
    assert_eq(run(loop), ({0: 1}, ['get', ('set', 0, 0), 'get', ('set', 0, 1)]))
    assert_eq(run(bad), ('ZeroDivisionError', []))
    assert_eq(run(bad_delete), ('ZeroDivisionError', []))
    assert_eq(run(sent), ({0: 9}, ['get', ('set', 0, 9)]))
check()
def local():
    check()
local()
c = C(); c["k"] = 1; del c["k"]
assert_eq(log, ['get', ('set', 'k', 1), 'get', ('del', 'k')])
