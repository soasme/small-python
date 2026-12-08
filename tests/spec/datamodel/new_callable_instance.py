# spec: PLS-315 10.2.1, 10.3
# description: A class whose __new__ is a callable instance calls it with the
# class followed by the arguments, as a static method, then initializes what
# it returns only when that is an instance of the class; a non-callable or
# raising __new__ raises from the call.
from harness import *
log = []
class Make:
    def __call__(self, cls, *args, **kwargs):
        log.append(("new", cls.__name__, args, kwargs))
        return object.__new__(cls) if args != ("other",) else "other"
class Raise:
    def __call__(self, *args): raise ValueError("boom")
class Plain: pass
def check():
    A = type("A", (), {"__new__": Make(), "__init__": lambda self, *args, **kwargs: log.append(("init", args, kwargs))})
    class Sub(A): pass
    del log[:]
    assert_eq((type(A(1, x=2)).__name__, type(Sub(3)).__name__, A("other")), ("A", "Sub", "other"))
    assert_eq(log, [("new", "A", (1,), {"x": 2}), ("init", (1,), {"x": 2}), ("new", "Sub", (3,), {}), ("init", (3,), {}),
                    ("new", "A", ("other",), {})])
    assert_raises(ValueError, type("B", (), {"__new__": Raise()}), message="boom")
    assert_raises(TypeError, type("C", (), {"__new__": Plain()}), message="'Plain' object is not callable")
check()
def local():
    check()
local()
