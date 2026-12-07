# spec: PLS-315 7.3.4, 10.3
# description: reading an attribute of an instance of a class derived from
# a built-in type (list, int, dict, str, bytes, tuple, Exception) finds a
# descriptor in the class and calls its __get__ with the instance and the
# class: a Python function or a callable instance; a data descriptor wins
# over the instance's __dict__, a non-data one loses to it; an
# AttributeError __get__ raises falls back to __getattr__, and getattr's
# default and hasattr see the same results.
from harness import *
log = []
class NonData:
    def __get__(self, instance, owner=None):
        log.append((type(instance).__name__, owner.__name__))
        return "get"
class Data(NonData):
    def __set__(self, instance, value): pass
class Refusing:
    def __get__(self, instance, owner=None):
        raise AttributeError("refused")
class Getter:
    def __call__(self, descriptor, instance, owner=None):
        return "called"
class CallableGet:
    __get__ = Getter()
def fallback(self, name):
    return "fallback " + name

def reads(base, kind):
    body = {"x": kind()}
    if kind is Refusing: body["__getattr__"] = fallback
    K = type("K", (base,), body)
    a = K()
    out = [a.x, getattr(a, "x"), getattr(a, "x", "default"), hasattr(a, "x")]
    if base is not tuple and base is not int and base is not str and base is not bytes:
        a.__dict__["x"] = "own"
        out.append(a.x)
    return out

def check():
    for base in (list, int, dict, str, bytes, tuple, Exception):
        own = base not in (tuple, int, str, bytes)
        log.clear()
        assert_eq(reads(base, NonData), ["get"] * 3 + [True] + (["own"] if own else []))
        assert_eq(log, [("K", "K")] * 4)
        assert_eq(reads(base, Data), ["get"] * 3 + [True] + (["get"] if own else []))
        assert_eq(reads(base, Refusing), ["fallback x"] * 3 + [True] + (["own"] if own else []))
        assert_eq(reads(base, CallableGet), ["called"] * 3 + [True] + (["own"] if own else []))

check()
def nested():
    check()
nested()
