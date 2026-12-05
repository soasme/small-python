# spec: PLS-315 7.3.6, 7.3.7
# description: a metaclass attribute named __name__ or __qualname__ that is
# not a data descriptor replaces type's descriptor in TypeGetAttr: the class
# reads its own __dict__ entry first, then the metaclass value or its
# __get__ result. Assignment and deletion reach the class __dict__, so a
# value of any type is accepted and a second deletion is an AttributeError.
# A data descriptor on the metaclass receives the read and refuses the write.
from harness import assert_eq, assert_raises

class Meta(type):
    __name__ = "meta"
class K(metaclass=Meta): pass
class Sub(K): pass
assert_eq((K.__name__, K.__qualname__, Sub.__name__), ("meta", "K", "meta"))
assert_eq("__name__" in K.__dict__, False)

K.__name__ = 5
assert_eq((K.__name__, K.__dict__["__name__"]), (5, 5))
del K.__name__
assert_eq(K.__name__, "meta")
with assert_raises(AttributeError) as caught:
    del K.__name__
assert_eq(str(caught.exception), "type object 'K' has no attribute '__name__'")

class Plain:
    __name__ = "inner"
class Q(Plain, metaclass=Meta): pass
assert_eq((Plain.__name__, Q.__name__), ("Plain", "inner"))

class Getter:
    def __get__(self, obj, owner): return ("got", obj.__qualname__, owner.__qualname__)
G = type("G", (type,), {"__name__": Getter()})
class L(metaclass=G): pass
assert_eq(L.__name__, ("got", "L", "G"))

class Property(type):
    @property
    def __name__(cls): return "prop"
class P(metaclass=Property): pass
assert_eq(P.__name__, "prop")
assert_raises(AttributeError, setattr, P, "__name__", "x")

class Renamed(type): pass
Renamed.__name__ = "renamed"
class R(metaclass=Renamed): pass
assert_eq((R.__name__, Renamed.__name__), ("R", "renamed"))
