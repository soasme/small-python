# spec: PLS-315 7.4.3, 7.2.4, 7.3.2, 10.3
# description: binding a keyword whose name is a str subclass compares it
# with each parameter name by RichCompare, so a staticmethod __eq__ is
# called with the name alone, a classmethod with the class and the name,
# and a property or a descriptor's __get__ gives the callable.
from harness import *
log = []
class St(str):
    __eq__ = staticmethod(lambda *a: (log.append(a), a == ("b",))[1])
    __hash__ = str.__hash__
class Cm(str):
    __eq__ = classmethod(lambda *a: (log.append(a), a[-1] == "b")[1])
    __hash__ = str.__hash__
class Pr(str):
    __eq__ = property(lambda s: (lambda o: (log.append((str(s), o)), o == "b")[1]))
    __hash__ = str.__hash__
def f(a, b): return a, b
def run(key):
    try: r = f(1, **{key: 2})
    except TypeError as e: r = "TypeError"
    taken = list(log); log.clear()
    return r, taken
def check():
    assert_eq(run(St("x")), ((1, 2), [("a",), ("b",)]))
    assert_eq(run(Cm("x")), ((1, 2), [(Cm, "a"), (Cm, "b")]))
    assert_eq(run(Pr("x")), ((1, 2), [("x", "a"), ("x", "b")]))
check()
def local():
    check()
local()
