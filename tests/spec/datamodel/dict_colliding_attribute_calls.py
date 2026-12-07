# spec: PLS-315 7.3.5, 7.3.8, 7.3.9, 19.3.11, 21.3.2
# description: an instance __dict__ holding a key of an attribute name's hash
# whose Python __eq__ answers False: reading the attribute by
# object.__getattribute__ (directly, from a __getattribute__ hook, past a
# non-data descriptor) and storing or deleting it by an assignment, del,
# setattr, delattr, object.__setattr__ and object.__delattr__ call that
# __eq__ and act on the name's own entry; a missing name raises
# AttributeError whose name is the name given.
from harness import *
log = []
class Name(str):
    pass
class Unequal:
    def __hash__(self): return hash("a")
    def __eq__(self, other):
        log.append("eq")
        return False
class NonData:
    def __get__(self, obj, owner=None):
        return "nget"
class Data:
    def __get__(self, obj, owner=None):
        return "dget"
    def __set__(self, obj, value):
        pass
def passing(self, n):
    return object.__getattribute__(self, n)
def make(kind, hooked, stored):
    ns = {"none": {}, "nondata": {"a": NonData()}, "data": {"a": Data()}, "value": {"a": "cls"}}[kind]
    if hooked: ns = dict(ns, __getattribute__=passing)
    o = type("C", (), ns)()
    object.__getattribute__(o, "__dict__")[Unequal()] = 1
    if stored: object.__getattribute__(o, "__dict__")["a"] = "own"
    return o
def read(kind, hooked, stored, how):
    log.clear()
    o = make(kind, hooked, stored)
    name = Name("a")
    try:
        r = how(o, name)
    except AttributeError as e:
        r = ("AttributeError", e.name is name)
    return r, bool(log)
def write(op):
    log.clear()
    o = make("none", False, False)
    try:
        op(o)
        r = "ok"
    except AttributeError as e:
        r = "AttributeError"
    d = object.__getattribute__(o, "__dict__")
    return r, sorted(type(k).__name__ for k in d), d.get("a"), bool(log)

def check():
    reads = [lambda o, n: object.__getattribute__(o, n), lambda o, n: getattr(o, n), lambda o, n: o.a]
    expected = {
        ("none", False): ("AttributeError", True), ("none", True): "own",
        ("nondata", False): "nget", ("nondata", True): "own",
        ("data", False): "dget", ("data", True): "dget",
        ("value", False): "cls", ("value", True): "own",
    }
    for (kind, stored), want in expected.items():
        for hooked in (False, True):
            for i, how in enumerate(reads):
                got, compared = read(kind, hooked, stored, how)
                if i == 2 and want[0] == "AttributeError": got = (got[0], True)
                assert_eq(got, want, repr((kind, stored, hooked, i)))
                if kind != "data" and not stored: assert_eq(compared, True, repr((kind, stored, hooked, i)))
    stored = ("ok", ["Unequal", "str"], 5, True)
    missing = ("AttributeError", ["Unequal"], None, True)
    def f1(o): o.a = 5
    def f2(o): setattr(o, "a", 5)
    def f3(o): object.__setattr__(o, "a", 5)
    def f4(o): o.a = 4; o.a = 5
    assert_eq([write(f) for f in (f1, f2, f3, f4)], [stored] * 4)
    assert_eq(write(lambda o: setattr(o, Name("a"), 5)), ("ok", ["Name", "Unequal"], 5, True))
    def d1(o): del o.a
    def d2(o): delattr(o, "a")
    def d3(o): object.__delattr__(o, "a")
    assert_eq([write(f) for f in (d1, d2, d3)], [missing] * 3)
    def d4(o): o.a = 5; del o.a
    def d5(o): o.a = 5; object.__delattr__(o, "a")
    assert_eq([write(f) for f in (d4, d5)], [("ok", ["Unequal"], None, True)] * 2)

check()
def nested():
    check()
nested()
