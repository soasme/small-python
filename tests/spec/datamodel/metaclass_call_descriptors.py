# spec: PLS-315 7.4.1, 7.3.2, 10.3, 13.3.4
# description: calling a class calls its metaclass's __call__ through
# CallSpecial, so a __call__ that is a descriptor's Python __get__, a
# property, a staticmethod or a classmethod, on the metaclass or one it
# inherits from, gives the callable, read once per call, for positional,
# keyword, unpacked and builtin-driven calls; an error from the read
# propagates.
from harness import *
L = []
class G:
    def __get__(s, o, t): L.append(("get", o.__name__, t.__name__)); return lambda *a, **k: (L.append((a, k)), "made")[1]
class M1(type): __call__ = G()
class M2(type): __call__ = property(lambda c: lambda *a, **k: (L.append(("p", c.__name__, a, k)), 2)[1])
class M3(type): __call__ = staticmethod(lambda *a, **k: (L.append(("s", len(a), k)), 3)[1])
class M4(type): __call__ = classmethod(lambda m, *a, **k: (L.append(("c", m.__name__, len(a), k)), 4)[1])
class M5(type): __call__ = property(lambda c: 1 / 0)
class Sub(M1): pass
def calls(M):
    X = M("X", (), {})
    out = []
    for f in (lambda: X(), lambda: X(1, k=2), lambda: X(*[1], **{"q": 3}), lambda: list(map(X, [1]))):
        try: r = f()
        except Exception as e: r = type(e).__name__
        out.append((r, list(L))); L.clear()
    return out
def check():
    def got(t):
        return [("get", "X", t)]
    for M in (M1, Sub):
        assert_eq(calls(M), [("made", got(M.__name__) + [((), {})]), ("made", got(M.__name__) + [((1,), {"k": 2})]),
                             ("made", got(M.__name__) + [((1,), {"q": 3})]), (["made"], got(M.__name__) + [((1,), {})])])
    assert_eq(calls(M2), [(2, [("p", "X", (), {})]), (2, [("p", "X", (1,), {"k": 2})]), (2, [("p", "X", (1,), {"q": 3})]),
                          ([2], [("p", "X", (1,), {})])])
    assert_eq(calls(M3), [(3, [("s", 0, {})]), (3, [("s", 1, {"k": 2})]), (3, [("s", 1, {"q": 3})]), ([3], [("s", 1, {})])])
    assert_eq(calls(M4), [(4, [("c", "M4", 0, {})]), (4, [("c", "M4", 1, {"k": 2})]), (4, [("c", "M4", 1, {"q": 3})]),
                          ([4], [("c", "M4", 1, {})])])
    assert_eq(calls(M5), [("ZeroDivisionError", [])] * 4)
check()
def local():
    check()
local()
