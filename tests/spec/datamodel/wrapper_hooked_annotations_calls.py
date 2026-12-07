# spec: PLS-315 20.6, 20.7
# description: reading __annotations__ of a staticmethod or classmethod
# wrapping a class whose metaclass has a Python __getattribute__ reads it
# from the class through that hook, by attribute or getattr, and keeps the
# copy, so a second read does not reach the hook; an exception from the
# hook propagates.
from harness import *
log = []
class Hooked(type):
    def __getattribute__(cls, name):
        if name == "__annotations__": log.append(name)
        return super().__getattribute__(name)
class T(metaclass=Hooked):
    x: int
class Raises(type):
    def __getattribute__(cls, name):
        if name == "__annotations__": raise KeyError("no")
        return super().__getattribute__(name)
class U(metaclass=Raises): pass

def check():
    log.clear()
    for w in (staticmethod(T), classmethod(T)):
        assert_eq(w.__annotations__, {"x": int})
        assert_eq(w.__annotations__, {"x": int})
    assert_eq(getattr(staticmethod(T), "__annotations__"), {"x": int})
    assert_raises(KeyError, getattr, staticmethod(U), "__annotations__")
    assert_eq(log, ["__annotations__"] * 3)

check()
def nested():
    check()
nested()
