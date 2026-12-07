# spec: PLS-315 10.2.1, 10.3, 20.2.5, 27.1.6
# description: calls with more than eight arguments, with and without
# keywords, read a descriptor __new__, __init__ or __call__ through its
# Python __get__ and call the result with every argument: a class call,
# type.__call__, an instance call, and map() over ten iterables calling a
# class or a Python function.
from harness import *
log = []
class Desc:
    def __init__(self, f): self.f = f
    def __get__(self, obj, cls):
        log.append("get")
        return self.f.__get__(obj, cls) if obj is not None else self.f
def init(self, *args, **kw): log.append(("init", len(args), sorted(kw)))
def new(cls, *args, **kw):
    log.append(("new", len(args), sorted(kw)))
    return object.__new__(cls)
class Init:
    __init__ = Desc(init)
class New:
    __new__ = Desc(new)
class Both:
    __new__ = Desc(new)
    __init__ = Desc(init)
class Call:
    __call__ = Desc(init)
def count(*args): return len(args)
def run(f):
    log.clear()
    f()
    return list(log)

def check():
    nine = range(9)
    assert_eq(run(lambda: Init(*nine)), ["get", ("init", 9, [])])
    assert_eq(run(lambda: Init(*nine, k=1)), ["get", ("init", 9, ["k"])])
    assert_eq(run(lambda: New(*nine)), ["get", ("new", 9, [])])
    assert_eq(run(lambda: New(*nine, k=1)), ["get", ("new", 9, ["k"])])
    assert_eq(run(lambda: Both(*range(12))), ["get", ("new", 12, []), "get", ("init", 12, [])])
    assert_eq(run(lambda: type.__call__(Init, *range(12))), ["get", ("init", 12, [])])
    assert_eq(run(lambda: type.__call__(Both, *range(10), k=2)), ["get", ("new", 10, ["k"]), "get", ("init", 10, ["k"])])
    assert_eq(run(lambda: Call()(*range(11))), ["get", ("init", 11, [])])
    assert_eq(run(lambda: list(map(Init, *[[1, 2]] * 10))), ["get", ("init", 10, []), "get", ("init", 10, [])])
    assert_eq(list(map(count, *[[1, 2]] * 10)), [10, 10])

check()
def nested():
    check()
nested()
