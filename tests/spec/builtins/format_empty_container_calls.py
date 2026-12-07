# spec: PLS-315 19.3.16, 7.5.5
# description: format(container, '') with an explicit empty spec takes the
# container's repr like format(container), calling its items' Python
# __repr__ in order, also in nested containers and set subclasses, or a
# __repr__ property, whose AttributeError leaves the default repr; another
# exception from __repr__ propagates. Called with a local or a display.
from harness import *
log = []
class R:
    def __init__(self, t): self.t = t
    def __hash__(self): return 1
    def __repr__(self):
        log.append(self.t)
        if self.t == "bad": raise LookupError("r")
        return "R" + self.t
class Sub(set): pass
def absent(self):
    log.append("absent")
    raise AttributeError("absent")
class P:
    __repr__ = property(lambda self: lambda: log.append("p") or "P")
class A:
    __repr__ = property(absent)

def fmt(x):
    return format(x, "")
def run():
    log.clear()
    out = [fmt([R("a")]), fmt((R("b"), 1)), fmt({1: R("c")}), fmt([Sub({R("d")})]),
           fmt([[R("e")]]), format([R("f")]), fmt([P()]), format({P()}, ""), fmt([A()])[:4]]
    try:
        fmt([R("g"), R("bad"), R("h")])
    except LookupError as e:
        out.append(e.args)
    return out, list(log)

expected = (["[Ra]", "(Rb, 1)", "{1: Rc}", "[Sub({Rd})]", "[[Re]]", "[Rf]", "[P]", "{P}", "[<A ", ("r",)],
            ["a", "b", "c", "d", "e", "f", "p", "p", "absent", "g", "bad"])
assert_eq(run(), expected)
def nested():
    assert_eq(run(), expected)
nested()
