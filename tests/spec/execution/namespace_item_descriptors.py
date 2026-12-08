# spec: PLS-315 19.3.14, 19.3.15, 16.4, 10.3
# description: Name loads, stores and deletions in exec and eval locals, in
# dictionary-subclass globals and in a class namespace from __prepare__
# dispatch through the mapping's __getitem__, __setitem__ and __delitem__ as
# special methods, so a descriptor's Python __get__ or a property may supply
# each; an import into such globals reads __lazy_modules__ the same way.
from harness import *
log = []
class Dsc:
    def __init__(s, f): s.f = f
    def __get__(s, o, t): return s.f.__get__(o, t)
def get_(s, k): log.append(("get", k)); return dict.__getitem__(s, k)
def set_(s, k, v): log.append(("set", k)); dict.__setitem__(s, k, v)
def del_(s, k): log.append(("del", k)); dict.__delitem__(s, k)
def forms(f):
    return {"descriptor": Dsc(f), "property": property(lambda s: lambda *a: f(s, *a))}
def check():
    for gname, g in forms(get_).items():
        for sname, st in forms(set_).items():
            for dname, d in forms(del_).items():
                NS = type("NS", (dict,), {"__getitem__": g, "__setitem__": st, "__delitem__": d})
                del log[:]
                ns = NS(x=5)
                exec("z = x\ny = z + 1\ndel z\nx += 1", {}, ns)
                assert_eq((eval("x + y", {}, ns), dict(ns)), (12, {"x": 6, "y": 6}))
                assert_eq(log, [("get", "x"), ("set", "z"), ("get", "z"), ("set", "y"), ("del", "z"), ("get", "x"), ("set", "x"),
                                ("get", "x"), ("get", "y")])
                class Meta(type):
                    @classmethod
                    def __prepare__(mcs, name, bases): return NS()
                class C(metaclass=Meta):
                    a = 1
                    b = a + 1
                    del a
                assert_eq((hasattr(C, "a"), C.b), (False, 2))
                g2 = NS(q=7, __builtins__=__builtins__)
                del log[:]
                exec("w = q\ndel q\nimport harness as h", g2)
                assert_eq((sorted(k for k in g2 if k != "__builtins__"), log[:3]),
                          (["h", "w"], [("get", "q"), ("set", "w"), ("del", "q")]))
                assert_eq(("get", "__lazy_modules__") in log, True)
check()
def local():
    check()
local()
