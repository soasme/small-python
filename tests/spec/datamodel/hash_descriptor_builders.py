# spec: PLS-315 10.3, 26
# description: A key whose __hash__ is a descriptor with a Python __get__,
# taken from an iterable by set(), frozenset(), dict.fromkeys(), dict(),
# set.union(), set.issuperset() and set.intersection(), or in a dict
# display: __get__ reads it once per key, with the key and its class,
# and what it gives is called with no arguments. An AttributeError from
# __get__ makes the key unhashable, another exception propagates, and a
# result that is not an int is a TypeError. Inside functions as at
# module level.
from harness import *

log = []
class Getter:
    def __init__(self, v): self.v = v
    def __get__(self, obj, owner):
        for _ in (): pass
        log.append(type(obj).__name__)
        v = self.v
        if v == "attr": raise AttributeError("gone")
        if v == "key": raise KeyError("k")
        return lambda: v
class A: __hash__ = Getter(1)
class B: __hash__ = Getter("attr")
class K: __hash__ = Getter("key")
class N: __hash__ = Getter("x")

def built():
    out = []
    for make in (lambda: set([A(), A()]), lambda: frozenset([A()]), lambda: dict.fromkeys([A()]), lambda: dict([(A(), 1)]),
                 lambda: {A(): 1, A(): 2}, lambda: set([B()]), lambda: frozenset([K()]), lambda: set([N()]),
                 lambda: set().union([A()]), lambda: {1}.issuperset([A()]), lambda: {1}.intersection([A()])):
        del log[:]
        try:
            r = make()
            out.append((r if isinstance(r, bool) else len(r), list(log)))
        except Exception as e:
            out.append((type(e).__name__, str(e), list(log)))
    return out

expected = [(2, ["A", "A"]), (1, ["A"]), (1, ["A"]), (1, ["A"]), (2, ["A", "A"]),
            ("TypeError", "cannot use 'B' as a set element (unhashable type: 'B')", ["B"]), ("KeyError", "'k'", ["K"]),
            ("TypeError", "cannot use 'N' as a set element (__hash__ method should return an integer)", ["N"]),
            (1, ["A"]), (False, ["A"]), (0, ["A"])]

def main():
    return built()

assert_eq(main(), expected)
assert_eq(built(), expected)
