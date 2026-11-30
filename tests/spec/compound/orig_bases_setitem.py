# spec: PLS-315 16.4.1
# description: When a class's bases change (__mro_entries__, or a generic
# class's Generic base), __orig_bases__ is stored through the namespace
# __prepare__ returned after the body's implicit names and before the
# metaclass is called: by its Python __setitem__, whose exception
# propagates and no class is made, in a class statement and in a direct
# __build_class__ call. Inside functions as at module level.
from harness import *

log = []
class Logged(dict):
    def __setitem__(self, key, value):
        for _ in (): pass
        log.append(key)
        dict.__setitem__(self, key, value)
class Refusing(dict):
    def __setitem__(self, key, value):
        for _ in (): pass
        if key == "__orig_bases__": raise KeyError("orig")
        dict.__setitem__(self, key, value)
class Meta(type):
    @classmethod
    def __prepare__(mcls, name, bases): return space()
    def __new__(mcls, name, bases, ns):
        log.append("new")
        return super().__new__(mcls, name, bases, dict(ns))
class Prepared(type):
    @classmethod
    def __prepare__(mcls, name, bases): return space()
class Entry:
    def __mro_entries__(self, bases): return (object,)

space = Logged

def stored():
    global space
    space = Logged
    del log[:]
    class G[T](metaclass=Meta): pass
    class H(Entry(), metaclass=Meta): pass
    class P(Entry(), metaclass=Prepared): pass
    out = [list(log), G.__orig_bases__[0].__origin__.__name__, type(H.__orig_bases__[0]).__name__, type(P.__orig_bases__[0]).__name__]
    del log[:]
    out.append((__build_class__(lambda: None, "K", Entry(), metaclass=Meta).__name__, list(log)))
    space = Refusing
    for meta in (Meta, Prepared):
        try:
            class F(Entry(), metaclass=meta): pass
            out.append("made")
        except KeyError as e:
            out.append(str(e))
    try: __build_class__(lambda: None, "K", Entry(), metaclass=Meta)
    except KeyError as e: out.append(str(e))
    return out

names = ["__module__", "__qualname__", "__firstlineno__"]
expected = [names + ["__type_params__", "__static_attributes__", "__orig_bases__", "new"] + names + ["__static_attributes__", "__orig_bases__", "new"]
            + names + ["__static_attributes__", "__orig_bases__"], "Generic", "Entry", "Entry",
            ("K", ["__orig_bases__", "new"]), "'orig'", "'orig'", "'orig'"]

def main():
    return stored()

assert_eq(main(), expected)
assert_eq(stored(), expected)
