# spec: PLS-315 15.6.3, 15.6.4, 26.1.1, 25.1.1, 7.7.7, 10.3
# description: A list subclass's __iter__ and a dict subclass's keys and
# __getitem__ supplied by a descriptor, property, static method or callable
# instance serve sequence patterns, a mapping pattern's ** rest, dict() and
# ** arguments; a __len__ or __length_hint__ in those forms gives list()
# and list.extend() their length hint.
from harness import *
log = []
class Call:
    def __init__(s, f): s.f = f
    def __call__(s, *a): return s.f(*a)
class Dsc:
    def __init__(s, f): s.f = f
    def __get__(s, o, t): return s.f.__get__(o, t)
forms = [
    Dsc,
    lambda f: property(lambda s: lambda *a: f(s, *a)),
    lambda f: staticmethod(lambda *a: f(None, *a)),
    lambda f: Call(lambda *a: f(None, *a)),
]
def call(*a, **k): return a, k
def check():
    for w in forms:
        L = type("L", (list,), {"__iter__": w(lambda s: (log.append("iter"), iter([7, 8]))[1])})
        D = type("D", (dict,), {"keys": w(lambda s: (log.append("keys"), ["a", "b"])[1]), "__getitem__": w(lambda s, k: (log.append(k), 5)[1]),
                                "__iter__": w(lambda s: (log.append("diter"), iter(["a"]))[1])})
        del log[:]
        match L([1, 2]):
            case [a, *b]: seq = (a, b)
        match D(a=1, b=2):
            case {"b": x, **rest}: mapping = (x, rest)
        assert_eq((seq, mapping), ((7, [8]), (2, {"a": 5})))
        assert_eq((dict(D(a=1, b=2)), call(**D(a=1, b=2))), ({"a": 5, "b": 5}, ((), {"a": 5, "b": 5})))
        assert_eq(log, ["iter"] + ["keys", "a", "b"] * 3)
        for hint in ("__len__", "__length_hint__"):
            H = type("H", (), {"__iter__": lambda s: iter([1, 2]), hint: w(lambda s: (log.append(hint), 9)[1])})
            del log[:]
            extended = []
            extended.extend(H())
            assert_eq((list(H()), extended, log), ([1, 2], [1, 2], [hint, hint]))
        Bad = type("Bad", (), {"__iter__": lambda s: iter([1]), "__length_hint__": w(lambda s: -1)})
        assert_raises(ValueError, list, Bad(), message="Bad.__length_hint__() must return a non-negative int")
check()
def local():
    check()
local()
