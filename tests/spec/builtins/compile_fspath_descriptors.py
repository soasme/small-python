# spec: PLS-315 19.3.10, 7.3.2, 10.3
# description: compile's filename calls __fspath__ through LookupSpecial: a
# descriptor's Python __get__, a property, a staticmethod or a classmethod
# gives the callable; a lookup that raises or gives None is replaced by the
# "os.PathLike" TypeError, while an error from the call propagates.
from harness import *
L = []
class G:
    def __get__(s, o, t): L.append(t.__name__); return lambda: "g"
def name(form):
    C = type("C", (), {"__fspath__": form})
    try: return compile("1", C(), "eval").co_filename
    except Exception as e: return type(e).__name__, str(e)
def check():
    assert_eq([name(form) for form in (G(), property(lambda s: lambda: "p"), staticmethod(lambda: "s"), classmethod(lambda c: b"k"))],
              ["g", "p", "s", "k"])
    assert_eq(L, ["C"]); L.clear()
    lookup = ("TypeError", "expected str, bytes or os.PathLike object, not C")
    assert_eq([name(form) for form in (property(lambda s: 1 / 0), property(lambda s: None), None)], [lookup] * 3)
    assert_eq(name(property(lambda s: lambda: 1 / 0)), ("ZeroDivisionError", "division by zero"))
    assert_eq(name(property(lambda s: lambda: 3)), ("TypeError", "expected C.__fspath__() to return str or bytes, not int"))
check()
def local():
    check()
local()
