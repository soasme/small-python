# spec: PLS-315 15.5.2, 7.3.2, 10.3
# description: async with reads __aexit__ and then __aenter__ with
# LookupSpecial, so a descriptor's Python __get__, a property, a
# staticmethod or a classmethod gives the callable, read once per
# statement, before __aenter__ is called and awaited; a getter's error
# propagates and a missing __aexit__ is reported.
from harness import *
L = []
class Aw:
    def __init__(s, v): s.v = v
    def __await__(s):
        L.append(("await", s.v))
        return s.v
        yield
class G:
    def __init__(s, n, r): s.n = n; s.r = r
    def __get__(s, o, t): L.append(("get", s.n)); return lambda *a: (L.append((s.n, len(a))), Aw(s.r))[1]
class M1:
    __aenter__ = G("enter", "v1"); __aexit__ = G("exit", False)
class M2:
    __aenter__ = property(lambda s: (lambda: Aw("v2"))); __aexit__ = staticmethod(lambda *a: Aw(True))
class M3:
    async def __aenter__(s): return "v3"
    __aexit__ = classmethod(lambda c, *a: Aw(None))
class Bad:
    __aenter__ = property(lambda s: 1 / 0)
    async def __aexit__(s, *a): pass
class NoExit:
    __aenter__ = G("enter", 1)
async def body(m, fail=False):
    async with m as v:
        L.append(("body", v))
        if fail: raise KeyError(1)
    return "done"
def run(co):
    try:
        co.send(None)
    except StopIteration as e: r = e.value
    except Exception as e: r = type(e).__name__
    taken = list(L); L.clear()
    return r, taken
def check():
    m1 = [("get", "exit"), ("get", "enter"), ("enter", 0), ("await", "v1"), ("body", "v1"), ("exit", 3), ("await", False)]
    assert_eq(run(body(M1())), ("done", m1))
    assert_eq(run(body(M1(), True)), ("KeyError", m1))
    assert_eq(run(body(M2())), ("done", [("await", "v2"), ("body", "v2"), ("await", True)]))
    assert_eq(run(body(M2(), True)), ("done", [("await", "v2"), ("body", "v2"), ("await", True)]))
    assert_eq(run(body(M3())), ("done", [("body", "v3"), ("await", None)]))
    assert_eq(run(body(M3(), True)), ("KeyError", [("body", "v3"), ("await", None)]))
    assert_eq(run(body(Bad())), ("ZeroDivisionError", []))
    assert_eq(run(body(NoExit())), ("TypeError", []))
    class Plain:
        def __init__(s, v): s.v = v
        def __await__(s): L.append(("await", s.v)); return iter([])
    class Meta(type):
        def __aenter__(s): return Plain("v4")
        def __aexit__(s, *a): return Plain(a[0] is not None)
    assert_eq(run(body(Meta("C", (), {}))), ("done", [("await", "v4"), ("body", None), ("await", False)]))
check()
def local():
    check()
local()
