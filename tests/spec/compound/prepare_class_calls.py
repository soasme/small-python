# spec: PLS-315 16.4.1, 16.4.2, 19.3.38
# description: a metaclass __prepare__ that is a class is called with the
# class name, the bases and the class keywords, by a class statement and by
# __build_class__; its Python __init__ runs, an exception from it
# propagates, and a builtin class given two arguments raises TypeError.
from harness import *
import builtins
log = []
class Namespace(dict):
    def __init__(self, *args, **keywords):
        log.append((args[:1], sorted(keywords)))
        super().__init__()
class Refuses:
    def __init__(self, *args, **keywords): raise KeyError("prepare")
class Meta(type):
    def __new__(mcls, name, bases, namespace, **keywords): return super().__new__(mcls, name, bases, dict(namespace))
    def __init__(cls, name, bases, namespace, **keywords): pass
def statement(prepare, **keywords):
    class C(metaclass=type("M", (Meta,), {"__prepare__": prepare}), **keywords):
        x = 1
    return C.x
def body():
    pass
def built(prepare, **keywords):
    return builtins.__build_class__(body, "C", metaclass=type("M", (Meta,), {"__prepare__": prepare}), **keywords).__name__
def run(make, prepare, **keywords):
    log.clear()
    try:
        result = make(prepare, **keywords)
    except Exception as e:
        result = (type(e).__name__, str(e))
    return result, log[:]

def check():
    for make, x in ((statement, 1), (built, "C")):
        assert_eq(run(make, Namespace), (x, [(("C",), [])]))
        assert_eq(run(make, Namespace, k=1, j=2), (x, [(("C",), ["j", "k"])]))
        assert_eq(run(make, staticmethod(Namespace)), (x, [(("C",), [])]))
        assert_eq(run(make, Refuses), (("KeyError", "'prepare'"), []))
        assert_eq(run(make, dict), (("TypeError", "dict expected at most 1 argument, got 2"), []))

check()
def nested():
    check()
nested()
