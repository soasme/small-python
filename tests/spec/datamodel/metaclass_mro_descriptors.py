# spec: PLS-315 7.1.4, 5.2.4, 20.2.6
# description: Class creation and __bases__ assignment call the metaclass mro
# as a special method: a descriptor's Python __get__, a property, a
# staticmethod, a classmethod or a callable instance supplies it, receiving the
# arguments that binding gives, and exceptions from the read or the call
# propagate.
from harness import *
log = []
class Dsc:
    def __init__(s, f): s.f = f
    def __get__(s, o, t): log.append("get"); return s.f.__get__(o, t)
def stop(kind, *a):
    log.append((kind, len(a)))
    raise LookupError(kind)
class CallInst:
    def __call__(s, *a): stop("inst", *a)
FORMS = {
    "descriptor": Dsc(lambda cls: (cls, object)),
    "property": property(lambda cls: lambda: (cls, object)),
    "static": staticmethod(lambda *a: stop("static", *a)),
    "classmethod": classmethod(lambda mcs, *a: stop("class", *a)),
    "function": lambda *a: stop("function", *a),
    "instance": CallInst(),
    "raises": Dsc(lambda cls: 1 / 0),
    "read raises": property(lambda cls: 1 / 0),
}
def made(form):
    Meta = type("Meta", (type,), {"mro": form})
    try:
        class A(metaclass=Meta): pass
        class B: pass
        A.__bases__ = (B,)
        return [k.__name__ for k in Meta("C", (), {}).__mro__] + [k.__name__ for k in A.__mro__]
    except Exception as e: return type(e).__name__
def check():
    del log[:]
    out = {name: made(form) for name, form in FORMS.items()}
    assert_eq(out, {"descriptor": ["C", "object", "A", "object"], "property": ["C", "object", "A", "object"],
                    "static": "LookupError", "classmethod": "LookupError", "function": "LookupError", "instance": "LookupError",
                    "raises": "ZeroDivisionError", "read raises": "ZeroDivisionError"})
    assert_eq(log, ["get"] * 3 + [("static", 0), ("class", 0), ("function", 1), ("inst", 0), "get"])
check()
def local():
    check()
local()
