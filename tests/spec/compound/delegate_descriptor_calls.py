# spec: PLS-315 13.16.3, 27.2.2, 10.3
# description: a yield from delegate's send, throw and close are found by
# ordinary attribute lookup when send(), throw() or close() reaches them,
# so a staticmethod, a descriptor's Python __get__ and a property each
# give the method, and a property may give another generator's native
# method; throw's three arguments reach it as given; a getter raising
# AttributeError counts as no method, a throw getter's other error leaves
# the generator suspended and a close getter's is unraisable. Inside
# functions as at module level.
from harness import *
log = []
class Base:
    def __iter__(self): return self
    def __next__(self): return 1
class Static(Base):
    throw = staticmethod(lambda *a: (log.append(("throw", len(a))), 3)[1])
    close = staticmethod(lambda: log.append("close"))
    send = staticmethod(lambda v: (log.append(("send", v)), 4)[1])
class Desc:
    def __init__(self, name): self.name = name
    def __get__(self, obj, owner):
        log.append(("get", self.name))
        if self.name == "close": return lambda: log.append("close")
        return lambda *a: (log.append((self.name, a[0] if self.name == "send" else len(a))), 5)[1]
class Described(Base):
    throw = Desc("throw"); close = Desc("close"); send = Desc("send")
class Delegating:
    def __init__(self): self.g = inner()
    def __iter__(self): return self
    def __next__(self): return next(self.g)
    throw = property(lambda self: self.g.throw)
    close = property(lambda self: self.g.close)
    send = property(lambda self: self.g.send)
def inner():
    try:
        while True: log.append(("inner", (yield 1)))
    except ValueError: yield 7
    finally: log.append("inner closed")
def raising(kind):
    def get(self):
        log.append("get")
        raise kind("no")
    return property(get)
class RaisesAttribute(Base):
    throw = close = send = raising(AttributeError)
class RaisesValue(Base):
    throw = close = send = raising(KeyError)
def gen(d):
    try:
        x = yield from d
        log.append(("returned", x))
    except BaseException as e:
        log.append(("caught", type(e).__name__))
        yield "after"
def run(cls, op):
    g = gen(cls()); next(g)
    try: log.append(("result", op(g)))
    except BaseException as e: log.append(("raised", type(e).__name__))
    log.append(("suspended", g.gi_suspended))
    try: g.close()
    except RuntimeError: log.append("ignored")
    result = list(log); log.clear()
    return result
def throw(g): return g.throw(ValueError)
def send(g): return g.send(9)
def close(g): return g.close()
def throw3(g): return g.throw(ValueError, ValueError("v"), None)
def refused(g): return g.throw(GeneratorExit, 1, 2)
def check():
    assert_eq(run(Static, throw), [('throw', 1), ('result', 3), ('suspended', True), 'close', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Static, send), [('send', 9), ('result', 4), ('suspended', True), 'close', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Static, close), ['close', ('caught', 'GeneratorExit'), ('raised', 'RuntimeError'), ('suspended', True)])
    assert_eq(run(Static, throw3), [('throw', 3), ('result', 3), ('suspended', True), 'close', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Static, refused), ['close', ('raised', 'TypeError'), ('suspended', True), 'close', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Described, throw), [('get', 'throw'), ('throw', 1), ('result', 5), ('suspended', True), ('get', 'close'), 'close', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Described, send), [('get', 'send'), ('send', 9), ('result', 5), ('suspended', True), ('get', 'close'), 'close', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Described, close), [('get', 'close'), 'close', ('caught', 'GeneratorExit'), ('raised', 'RuntimeError'), ('suspended', True)])
    assert_eq(run(Described, throw3), [('get', 'throw'), ('throw', 3), ('result', 5), ('suspended', True), ('get', 'close'), 'close', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Described, refused), [('get', 'close'), 'close', ('raised', 'TypeError'), ('suspended', True), ('get', 'close'), 'close', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Delegating, throw), [('result', 7), ('suspended', True), 'inner closed', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Delegating, send), [('inner', 9), ('result', 1), ('suspended', True), 'inner closed', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Delegating, close), ['inner closed', ('caught', 'GeneratorExit'), ('raised', 'RuntimeError'), ('suspended', True)])
    assert_eq(run(Delegating, throw3), [('result', 7), ('suspended', True), 'inner closed', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(Delegating, refused), ['inner closed', ('raised', 'TypeError'), ('suspended', True), ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(RaisesAttribute, throw), ['get', ('caught', 'ValueError'), ('result', 'after'), ('suspended', True)])
    assert_eq(run(RaisesAttribute, send), ['get', ('caught', 'AttributeError'), ('result', 'after'), ('suspended', True)])
    assert_eq(run(RaisesAttribute, close), ['get', ('caught', 'GeneratorExit'), ('raised', 'RuntimeError'), ('suspended', True)])
    assert_eq(run(RaisesAttribute, throw3), ['get', ('caught', 'ValueError'), ('result', 'after'), ('suspended', True)])
    assert_eq(run(RaisesAttribute, refused), ['get', ('raised', 'TypeError'), ('suspended', True), 'get', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(RaisesValue, throw), ['get', ('raised', 'KeyError'), ('suspended', True), 'get', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(RaisesValue, send), ['get', ('caught', 'KeyError'), ('result', 'after'), ('suspended', True)])
    assert_eq(run(RaisesValue, close), ['get', ('caught', 'GeneratorExit'), ('raised', 'RuntimeError'), ('suspended', True)])
    assert_eq(run(RaisesValue, throw3), ['get', ('raised', 'KeyError'), ('suspended', True), 'get', ('caught', 'GeneratorExit'), 'ignored'])
    assert_eq(run(RaisesValue, refused), ['get', ('raised', 'TypeError'), ('suspended', True), 'get', ('caught', 'GeneratorExit'), 'ignored'])
check()
def local():
    check()
local()
