# spec: PLS-315 28.3, 9.2.1
# description: The mapping methods of a function frame's locals proxy: lookups, removal, copies, comparison, union and update.
from harness import *

def current():
    try:
        raise ValueError
    except ValueError as e:
        return e.__traceback__.tb_frame.f_back

def refusals(p):
    for call, message in ((lambda: p.pop(y=1), "FrameLocalsProxy.pop() takes no keyword arguments"),
                          (lambda: p.get("x", y=1), "FrameLocalsProxy.get() takes no keyword arguments"),
                          (lambda: p.copy(1), "FrameLocalsProxy.copy() takes no arguments (1 given)"),
                          (lambda: p.update(), "FrameLocalsProxy.update() takes exactly one argument (0 given)"),
                          (lambda: p.__getitem__(1, 2), "FrameLocalsProxy.__getitem__() takes exactly one argument (2 given)"),
                          (lambda: p.__reversed__(y=1), "FrameLocalsProxy.__reversed__() takes no keyword arguments"),
                          (lambda: p.__setitem__(1), "__setitem__ expected 2 arguments, got 1"),
                          (lambda: p.__len__(1), "expected 0 arguments, got 1"),
                          (lambda: p.__or__(y=1), "wrapper __or__() takes no keyword arguments")):
        assert_eq(str(assert_raises(TypeError, call)), message)
    kinds = [type(type(p).__dict__[name]).__name__ for name in ("__getitem__", "__contains__", "__reversed__", "__setitem__")]
    assert_eq(kinds, ["method_descriptor", "method_descriptor", "method_descriptor", "wrapper_descriptor"])

def demo():
    x = 1
    p = current().f_locals
    Proxy = type(p)
    assert_raises(TypeError, Proxy.keys, 1, message="descriptor 'keys' for 'FrameLocalsProxy' objects doesn't apply to a 'int' object")
    assert_raises(TypeError, p.get, message="get expected 1 or 2 arguments")
    assert_raises(TypeError, p.pop, message="pop expected at least 1 argument, got 0")
    assert_raises(TypeError, p.pop, 1, 2, 3, message="pop expected at most 2 arguments, got 3")
    refusals(p)
    assert_raises(KeyError, lambda: p["nope"], message="\"local variable ''nope'' is not defined\"")
    assert_eq(p.setdefault("y", 5), 5)
    assert_eq(p.get("zz", 7), 7)
    assert_true("x" in p)
    assert_false("zz" in p)
    assert_raises(ValueError, p.pop, "x", message="cannot remove local variables from FrameLocalsProxy")
    p["extra"] = 3
    assert_eq(p.pop("extra"), 3)
    assert_eq(p.pop("extra", 9), 9)
    assert_raises(KeyError, p.pop, "extra")
    assert_eq(sorted(p.copy()), ["Proxy", "p", "x", "y"])
    assert_eq(type(p.copy()), dict)
    assert_true(repr(p).startswith("{'x': 1, 'Proxy': <class "))
    assert_true(p == p)
    assert_false(p == {"x": 1})
    assert_true(p != 3)
    assert_is(p.__eq__(3), NotImplemented)
    assert_is(p.__or__(3), NotImplemented)
    union = p | {"q": 1}
    assert_eq((type(union), union["q"], union["x"]), (dict, 1, 1))
    assert_eq(({} | p)["x"], 1)
    assert_raises(TypeError, p.update, 3, message="update() argument must be dict or another FrameLocalsProxy")
    assert_is(p.update({"q": 2}), None)
    assert_eq(p["q"], 2)
demo()

# A free variable reads and writes the enclosing function's cell through f_locals.
def outer():
    x = 1
    def inner():
        frame = current()
        seen = (frame.f_locals["x"], "x" in frame.f_locals)
        frame.f_locals["x"] = 5
        return seen, x
    return inner(), x
assert_eq(outer(), (((1, True), 5), 5))

def proxy_methods():
    x = 1
    proxy = host.frame().f_locals
    return proxy.__repr__(), type(proxy).__repr__(proxy), proxy.__eq__(1)
assert_eq(proxy_methods(), ("{'x': 1, 'proxy': {...}}", "{'x': 1, 'proxy': {...}}", NotImplemented))
