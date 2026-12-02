# spec: PLS-315 7.3.2, 7.3.4, 7.3.7, 20.6, 20.7
# description: Hooks that are a staticmethod are called without the object,
# ones that are a classmethod with the object's class, a callable instance
# that is no descriptor by its own __call__, and another object's bound
# method with that object: an item store
# and deletion, __getattr__ after a failed read and __getattribute__ before
# it, a class's __init__, also through map(), a descriptor's __set_name__
# and a base's __init_subclass__ (bound to the new class), a class body
# namespace's __setitem__ and __delitem__, and the __getitem__ of exec()
# globals reading __lazy_modules__ before an import; a __slots__ member holding
# __setitem__ or __getattr__ is called without the instance.
from harness import *

log = []

class Fn:
    def __init__(self, body): self.body = body
    def __call__(self, *a, **k):
        log.append("Fn")
        return self.body(*a, **k)
    def bound(self, *a, **k):
        log.append("bound")
        return self.body(*a, **k)

def forms(name, body):
    """body as a staticmethod, as a classmethod that logs its class, and as
    a callable instance that logs Fn."""
    def cm(cls, *a, **k):
        log.append(cls.__name__)
        return body(*a, **k)
    return [("S", {name: staticmethod(body)}), ("C", {name: classmethod(cm)}), ("I", {name: Fn(body)}), ("B", {name: Fn(body).bound})]

def each(name, body, use, base=object):
    out = []
    for tag, ns in forms(name, body):
        cls = type(tag, (base,), ns)
        del log[:]
        try: value = use(cls)
        except Exception as e: value = (type(e).__name__, str(e))
        out.append((value, log[:]))
    return out

def store(o):
    o["k"] = 1
    del o["k"]
    return "stored"

def attributes(o):
    return o.zz, getattr(o, "yy"), hasattr(o, "q"), getattr(o, "q", 0)

def getattribute(n):
    log.append(("get", n))
    if n == "miss": raise AttributeError(n)
    return n.upper()

def init(*a, **k):
    log.append(("init", a, k))

def created(base):
    class T(base, x=1):
        pass
    return T.__name__

def named(cls):
    class Owner:
        a = cls()
    return Owner.__name__

def namespaced(ns_class):
    class Meta(type):
        @classmethod
        def __prepare__(m, name, bases): return ns_class()
    class K(metaclass=Meta):
        x = 1
        del x
    return [e for e in log if not isinstance(e, str) and e[1] in ("x",)]

def listing(k):
    log.append(("get", k))
    raise KeyError(k)

def lazy(G):
    try: exec("import nowhere_q", G())
    except ImportError as e: return type(e).__name__

class Slotted:
    __slots__ = ("__setitem__", "__getattr__")

def main():
    out = [
        each("__setitem__", lambda k, v: log.append(("set", k, v)), lambda C: store(C()), dict),
        each("__delitem__", lambda k: log.append(("del", k)), lambda C: store(C()), dict),
        each("__getattr__", lambda n: n * 2, lambda C: attributes(C())),
        each("__getattribute__", getattribute, lambda C: (C().x, getattr(C(), "miss", 7))),
        each("__init__", init, lambda C: (type(C(1, k=2)).__name__, len(list(map(C, [3, 4]))))),
        each("__set_name__", lambda owner, name: log.append(("set_name", owner.__name__, name)), named),
        each("__init_subclass__", lambda **kw: log.append(("subclass", kw)), created),
        each("__getitem__", listing, lazy, dict),
        each("__setitem__", lambda k, v: log.append(("set", k)), lambda C: namespaced(type("NS", (C,), {"__delitem__": staticmethod(lambda k: log.append(("del", k)))})), dict),
    ]
    s = Slotted()
    s.__setitem__ = lambda k, v: log.append(("slot set", k, v))
    s.__getattr__ = lambda n: ("slot", n)
    del log[:]
    s[1] = 2
    out.append((s.zz, log[:]))
    return out

assert_eq(main(), [[(('KeyError', "'k'"), [('set', 'k', 1)]), (('KeyError', "'k'"), ['C', ('set', 'k', 1)]), (('KeyError', "'k'"), ['Fn', ('set', 'k', 1)]), (('KeyError', "'k'"), ['bound', ('set', 'k', 1)])], [('stored', [('del', 'k')]), ('stored', ['C', ('del', 'k')]), ('stored', ['Fn', ('del', 'k')]), ('stored', ['bound', ('del', 'k')])], [(('zzzz', 'yyyy', True, 'qq'), []), (('zzzz', 'yyyy', True, 'qq'), ['C', 'C', 'C', 'C']), (('zzzz', 'yyyy', True, 'qq'), ['Fn', 'Fn', 'Fn', 'Fn']), (('zzzz', 'yyyy', True, 'qq'), ['bound', 'bound', 'bound', 'bound'])], [(('X', 7), [('get', 'x'), ('get', 'miss')]), (('X', 7), ['C', ('get', 'x'), 'C', ('get', 'miss')]), (('X', 7), ['Fn', ('get', 'x'), 'Fn', ('get', 'miss')]), (('X', 7), ['bound', ('get', 'x'), 'bound', ('get', 'miss')])], [(('S', 2), [('init', (1,), {'k': 2}), ('init', (3,), {}), ('init', (4,), {})]), (('C', 2), ['C', ('init', (1,), {'k': 2}), 'C', ('init', (3,), {}), 'C', ('init', (4,), {})]), (('I', 2), ['Fn', ('init', (1,), {'k': 2}), 'Fn', ('init', (3,), {}), 'Fn', ('init', (4,), {})]), (('B', 2), ['bound', ('init', (1,), {'k': 2}), 'bound', ('init', (3,), {}), 'bound', ('init', (4,), {})])], [('Owner', [('set_name', 'Owner', 'a')]), ('Owner', ['C', ('set_name', 'Owner', 'a')]), ('Owner', ['Fn', ('set_name', 'Owner', 'a')]), ('Owner', ['bound', ('set_name', 'Owner', 'a')])], [('T', [('subclass', {'x': 1})]), ('T', ['T', ('subclass', {'x': 1})]), ('T', ['Fn', ('subclass', {'x': 1})]), ('T', ['bound', ('subclass', {'x': 1})])], [('ModuleNotFoundError', [('get', '__lazy_modules__')]), ('ModuleNotFoundError', ['C', ('get', '__lazy_modules__')]), ('ModuleNotFoundError', ['Fn', ('get', '__lazy_modules__')]), ('ModuleNotFoundError', ['bound', ('get', '__lazy_modules__')])], [([('set', 'x'), ('del', 'x')], [('set', '__module__'), ('set', '__qualname__'), ('set', '__firstlineno__'), ('set', 'x'), ('del', 'x'), ('set', '__static_attributes__')]), ([('set', 'x'), ('del', 'x')], ['NS', ('set', '__module__'), 'NS', ('set', '__qualname__'), 'NS', ('set', '__firstlineno__'), 'NS', ('set', 'x'), ('del', 'x'), 'NS', ('set', '__static_attributes__')]), ([('set', 'x'), ('del', 'x')], ['Fn', ('set', '__module__'), 'Fn', ('set', '__qualname__'), 'Fn', ('set', '__firstlineno__'), 'Fn', ('set', 'x'), ('del', 'x'), 'Fn', ('set', '__static_attributes__')]), ([('set', 'x'), ('del', 'x')], ['bound', ('set', '__module__'), 'bound', ('set', '__qualname__'), 'bound', ('set', '__firstlineno__'), 'bound', ('set', 'x'), ('del', 'x'), 'bound', ('set', '__static_attributes__')])], (('slot', 'zz'), [('slot set', 1, 2)])])
