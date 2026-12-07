# spec: PLS-315 7.3.8, 7.3.9, 20.2.7
# description: type.__setattr__ and type.__delattr__ of a class, called
# directly or through super() in a metaclass hook, call a data descriptor's
# Python __set__ or __delete__ found on the metaclass, with the class; an
# exception from it propagates; a name the metaclass does not describe is
# stored in or deleted from the class dictionary.
from harness import *
log = []
class D:
    def __get__(self, o, t=None): return "got"
    def __set__(self, o, v):
        log.append(("set", o.__name__, v))
        if v == "bad": raise KeyError("set")
    def __delete__(self, o):
        log.append(("del", o.__name__))
class M(type):
    a = D()
    def __setattr__(cls, name, value):
        super(M, cls).__setattr__(name, value)
    def __delattr__(cls, name):
        super(M, cls).__delattr__(name)
class C(metaclass=M): pass

def check():
    log.clear()
    type.__setattr__(C, "a", 1)
    type.__delattr__(C, "a")
    C.a = 2
    del C.a
    assert_raises(KeyError, type.__setattr__, C, "a", "bad")
    type.__setattr__(C, "z", 3)
    assert_eq((C.z, C.a), (3, "got"))
    type.__delattr__(C, "z")
    assert_eq("z" in C.__dict__, False)
    assert_eq(log, [("set", "C", 1), ("del", "C"), ("set", "C", 2), ("del", "C"), ("set", "C", "bad")])

check()
def nested():
    check()
nested()
