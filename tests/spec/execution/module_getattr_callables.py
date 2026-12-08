# spec: PLS-315 17.2
# description: A module's __getattr__ entry is called with the missing name
# whatever kind of callable it is: a static method, a bound method, a
# callable instance, one whose __call__ is a descriptor, or a class, for
# attribute reads, getattr and hasattr; an AttributeError it raises gives
# getattr's default and hasattr's False.
from harness import *
import harness
log = []
class Call:
    def __init__(self, f): self.f = f
    def __call__(self, *args): return self.f(*args)
def found(name):
    if name == "absent": raise AttributeError(name)
    log.append(name)
    return name.upper()
class Dsc:
    def __init__(self, f): self.f = f
    def __get__(self, obj, owner): return self.f.__get__(obj, owner)
class Described:
    __call__ = Dsc(lambda self, name: found(name))
class Found(str):
    def __new__(cls, name): return found(name)
def check():
    for entry in (staticmethod(found), Call(found).__call__, Call(found), Described(), Found):
        module = type(harness)("callables")
        module.__getattr__ = entry
        del log[:]
        assert_eq((module.ab, getattr(module, "cd"), getattr(module, "absent", "dflt"), hasattr(module, "ef"), hasattr(module, "absent")),
                  ("AB", "CD", "dflt", True, False))
        assert_eq(log, ["ab", "cd", "ef"])
check()
def local():
    check()
local()
