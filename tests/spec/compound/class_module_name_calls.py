# spec: PLS-315 16.4.2
# description: a class body stores __module__ from the name __name__, read
# as a load of the body reads it: from the globals, then from a builtins
# mapping, calling its Python __missing__ and the Python __eq__ of a key
# with the same hash; a missing __name__ raises NameError from the body.
# A namespace from __prepare__ whose Python __getitem__ raises KeyError, or
# that hooks only __setitem__, falls back to the same reads.
from harness import *
log = []
def build(*args, **kwds):
    return __build_class__(*args, **kwds)
class Logging(dict):
    def __missing__(self, key):
        log.append(key)
        if key == "__build_class__": return build
        if key == "__name__": return "missed"
        raise KeyError(key)
class Key:
    def __hash__(self): return hash("__name__")
    def __eq__(self, other):
        log.append("eq")
        return False
class Nameless(Logging):
    def __missing__(self, key):
        if key == "__name__":
            log.append(key)
            raise KeyError(key)
        return super().__missing__(key)

class Gets(dict):
    def __getitem__(self, key):
        log.append("get")
        return dict.__getitem__(self, key)
class Sets(dict):
    def __setitem__(self, key, value):
        log.append("set")
        dict.__setitem__(self, key, value)
def preparing(namespace):
    return type("M", (type,), {"__prepare__": lambda name, bases: namespace()})

def run(builtins, named, meta=type):
    log.clear()
    ns = {"__builtins__": builtins, "M": meta}
    if named: ns["__name__"] = "m"
    try:
        exec("class C(metaclass=M):\n    class D: pass\nr = (C.__module__, C.D.__module__)", ns)
        return ns["r"], sorted(set(log))
    except NameError as e:
        return "NameError", sorted(set(log))

def check():
    assert_eq(run(Logging(), 1), (("m", "m"), ["__build_class__"]))
    assert_eq(run(Logging(), 0), (("missed", "missed"), ["__build_class__", "__name__"]))
    assert_eq(run(Logging({Key(): 0}), 0), (("missed", "missed"), ["__build_class__", "__name__", "eq"]))
    assert_eq(run(Nameless({Key(): 0}), 0), ("NameError", ["__build_class__", "__name__", "eq"]))
    assert_eq(run(Logging(), 0, preparing(Gets)), (("missed", "missed"), ["__build_class__", "__name__", "get"]))
    assert_eq(run(Nameless(), 0, preparing(Gets)), ("NameError", ["__build_class__", "__name__", "get"]))
    assert_eq(run(Logging(), 0, preparing(Sets)), (("missed", "missed"), ["__build_class__", "__name__", "set"]))
    assert_eq(run(Logging(), 1, preparing(Sets)), (("m", "m"), ["__build_class__", "set"]))

check()
def nested():
    check()
nested()
