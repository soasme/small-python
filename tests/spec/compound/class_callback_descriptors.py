# spec: PLS-315 16.4.3, 7.3.2, 10.3
# description: class creation calls each attribute's __set_name__ found by
# LookupSpecial, so a property or a descriptor's Python __get__ gives the
# callable; an error from that read propagates without the __set_name__
# note, while an error from the call carries it. __init_subclass__ is read
# from super(cls, cls): a descriptor's __get__ receives None and the class,
# a function set on the base after creation is called unbound, and a
# property is returned unchanged and is not callable. Class statements,
# type() and a metaclass call behave alike.
from harness import *
log = []
class G:
    def __get__(self, o, t):
        log.append(("get", type(o).__name__, t.__name__))
        return lambda owner, name: log.append(("set", owner.__name__, name))
class V:
    __set_name__ = G()
class P:
    __set_name__ = property(lambda s: (lambda owner, name: log.append(("pset", owner.__name__, name))))
class ReadFails:
    __set_name__ = property(lambda s: 1 / 0)
class CallFails:
    __set_name__ = property(lambda s: (lambda owner, name: 1 / 0))
class IG:
    def __get__(self, o, t):
        log.append(("iget", o, t.__name__))
        return lambda **k: log.append(("init", t.__name__, k))
class Base:
    __init_subclass__ = IG()
class Raw: pass
Raw.__init_subclass__ = lambda **k: log.append(("raw", k))
class Prop:
    __init_subclass__ = property(lambda s: print)
class M(type): pass
def taken():
    t = list(log); log.clear()
    return t
def check():
    class C:
        a = V(); b = P()
    assert_eq(taken(), [("get", "V", "V"), ("set", "C", "a"), ("pset", "C", "b")])
    type("T", (), {"x": P(), "y": V()})
    assert_eq(taken(), [("pset", "T", "x"), ("get", "V", "V"), ("set", "T", "y")])
    M("U", (), {"z": V()})
    assert_eq(taken(), [("get", "V", "V"), ("set", "U", "z")])
    try:
        class D:
            x = ReadFails()
    except ZeroDivisionError as e:
        assert_eq(hasattr(e, "__notes__"), False)
    try:
        class E:
            x = CallFails()
    except ZeroDivisionError as e:
        assert_eq(e.__notes__, ["Error calling __set_name__ on 'CallFails' instance 'x' in 'E'"])
    class S(Base, q=1):
        a = V()
    assert_eq(taken(), [("get", "V", "V"), ("set", "S", "a"), ("iget", None, "S"), ("init", "S", {"q": 1})])
    type("S2", (Base,), {}, r=2)
    assert_eq(taken(), [("iget", None, "S2"), ("init", "S2", {"r": 2})])
    class R(Raw, a=1): pass
    type("R2", (Raw,), {}, b=2)
    assert_eq(taken(), [("raw", {"a": 1}), ("raw", {"b": 2})])
    try:
        class Q(Prop): pass
    except TypeError as e:
        assert_eq(str(e), "'property' object is not callable")
check()
def local():
    check()
local()
def gen():
    check()
    yield 1
assert_eq(list(gen()), [1])
