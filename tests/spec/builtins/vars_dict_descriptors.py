# spec: PLS-315 19.3.36, 7.3.4, 10.3
# description: vars(object) reads __dict__ as an ordinary attribute, so a
# property, a descriptor's Python __get__ or __getattribute__
# supplies it; an AttributeError from the read becomes the TypeError, and
# any other exception propagates.
from harness import *
class G:
    def __get__(s, o, t): return {"g": t.__name__}
class Missing:
    def __get__(s, o, t): raise AttributeError("x")
def check():
    A = type("A", (), {"__dict__": property(lambda s: {"v": 1})})
    B = type("B", (), {"__dict__": G()})
    assert_eq((vars(A()), vars(B()), type(vars(B)).__name__), ({"v": 1}, {"g": "B"}, "mappingproxy"))
    class W:
        def __getattr__(s, n): return {"ga": n}
    class W2:
        def __getattribute__(s, n): return {"gb": n}
    assert_eq((vars(W()), vars(W2()), list(map(vars, [A()]))), ({}, {"gb": "__dict__"}, [{"v": 1}]))
    for bad, error in ((type("C", (), {"__dict__": Missing()}), "TypeError"), (type("D", (), {"__dict__": property(lambda s: 1 / 0)}), "ZeroDivisionError")):
        try: vars(bad())
        except Exception as e: assert_eq(type(e).__name__, error)
        else: raise AssertionError("no error")
    try: vars(1)
    except TypeError as e: assert_eq(str(e), "vars() argument must have __dict__ attribute")
check()
def local():
    check()
local()
