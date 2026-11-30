# spec: PLS-315 16.4.1, 16.7
# description: A generic class's body stores __type_params__: the
# namespace's .type_params, read after __firstlineno__ is stored, else the
# tuple of the parameter objects its type-parameter scope made, whatever
# the body function a __build_class__ hook receives holds: that function's
# own __type_params__ is empty, and setting it changes nothing. The
# implicit names go through the namespace a metaclass's __prepare__
# returns, in order: a Python __setitem__ sees each, a dict subclass's
# __missing__ each lookup of an absent name, and __name__, which it does
# not answer, is read from the globals. Inside functions as at module level.
from harness import *

builtin_builder = __build_class__
seen = []
def builder(func, name, *bases, **kwds):
    seen.append(func.__type_params__)
    func.__type_params__ = ("X",)
    return builtin_builder(func, name, *bases, **kwds)

class Logged(dict):
    def __setitem__(self, key, value):
        for _ in (): pass
        log.append(key)
        dict.__setitem__(self, key, value)
class Missing(dict):
    def __missing__(self, key):
        for _ in (): pass
        log.append(("missing", key))
        raise KeyError(key)
class Shadow(dict):
    def __init__(self): super().__init__({".type_params": ("shadow",)})
class Meta(type):
    @classmethod
    def __prepare__(mcls, name, bases): return space()
    def __new__(mcls, name, bases, ns): return super().__new__(mcls, name, bases, dict(ns))

log = []
space = Logged

def made():
    del seen[:], log[:]
    ns = {"__builtins__": dict(vars(builtin_builder.__self__), __build_class__=builder), "__name__": "mod"}
    exec("class G[T, *Ts]: pass", ns)
    G = ns["G"]
    global space
    space = Logged
    class L[U](metaclass=Meta): pass
    logged = list(log)
    space = Missing
    del log[:]
    class M[V](metaclass=Meta): x = 1
    space = Shadow
    class S[W](metaclass=Meta): pass
    return ([p.__name__ for p in G.__type_params__], seen, G.__module__, logged, L.__type_params__[0].__name__,
            log, M.__module__, M.__type_params__[0].__name__, M.x, S.__type_params__, S.__parameters__[0].__name__)

expected = (["T", "Ts"], [()], "mod",
            ["__module__", "__qualname__", "__firstlineno__", "__type_params__", "__static_attributes__", "__orig_bases__"], "U",
            [("missing", "__name__"), ("missing", ".type_params")], __name__, "V", 1, ("shadow",), "W")

def main():
    return made()

assert_eq(main(), expected)
assert_eq(made(), expected)
