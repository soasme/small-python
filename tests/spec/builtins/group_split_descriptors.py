# spec: PLS-315 21.4.3, 18.4
# description: split(), subgroup() and except* read derive as an ordinary
# attribute, so a descriptor's Python __get__, a property, a staticmethod, a
# classmethod or a callable instance supplies it; a condition that is an
# instance whose __call__ comes from a descriptor or property is called like
# any callable. Exceptions from reading or calling derive propagate.
from harness import *
log = []
class Dsc:
    def __init__(s, f): s.f = f
    def __get__(s, o, t): log.append("get"); return s.f.__get__(o, t)
class Call:
    def __call__(s, excs): log.append("instance"); return Group("i", excs)
class ByDescriptor:
    __call__ = Dsc(lambda s, e: isinstance(e, KeyError))
class ByProperty:
    __call__ = property(lambda s: lambda e: isinstance(e, KeyError))
DERIVES = {"descriptor": Dsc(lambda s, excs: Group("d", excs)), "property": property(lambda s: lambda excs: Group("p", excs)),
           "static": staticmethod(lambda excs: Group("s", excs)), "class": classmethod(lambda cls, excs: cls("c", excs)),
           "instance": Call(), "raises": Dsc(lambda s, excs: 1 / 0)}
def check():
    global Group
    out = {}
    for name, derive in DERIVES.items():
        Group = type("Group", (ExceptionGroup,), {"derive": derive})
        g = Group("g", [KeyError(1), ValueError(2)])
        row = []
        for condition in (KeyError, ByDescriptor(), ByProperty()):
            try:
                match, rest = g.split(condition)
                row.append((match.message, [type(e).__name__ for e in match.exceptions], rest.message, g.subgroup(condition).message))
            except ZeroDivisionError: row.append("raised")
        try:
            try: raise g
            except* KeyError as e: row.append(e.message)
            except* ValueError as e: row.append(e.message)
        except ZeroDivisionError: row.append("star raised")
        out[name] = row
    return out
expected = {name: [(n, ["KeyError"], n, n)] * 3 + [n, n] for name, n in (("descriptor", "d"), ("property", "p"), ("static", "s"),
                                                                     ("class", "c"), ("instance", "i"))}
expected["raises"] = ["raised"] * 3 + ["star raised"]
assert_eq(check(), expected)
def local():
    assert_eq(check(), expected)
local()
