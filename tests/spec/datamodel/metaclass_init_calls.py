# spec: PLS-315 20.2.5, 16.4.2, 16.4.3
# description: calling a metaclass whose __new__ is type.__new__ and whose
# __init__ is Python code (directly, by type.__call__, through super() in an
# outer metaclass __call__, or by a class statement whose __build_class__ is
# Python code) makes the class through type.__new__, calling __set_name__
# and __init_subclass__ with the keywords, then calls __init__ with the
# same arguments; a descriptor __prepare__ is read through its Python
# __get__ after __mro_entries__.
import builtins
from harness import *
log = []
class D:
    def __set_name__(self, owner, name):
        log.append("set_name " + name)
class B:
    def __init_subclass__(cls, **kw):
        log.append(("init_subclass", kw))
class Meta(type):
    def __init__(cls, name, bases, ns, **kw):
        log.append(("init", kw))
        super().__init__(name, bases, ns)
class Ret(type):
    def __init__(cls, *a, **kw): return 5
class Outer(type):
    def __call__(cls, *a, **kw):
        log.append("outer")
        return super().__call__(*a, **kw)
class Inner(type, metaclass=Outer):
    def __init__(cls, *a, **kw): log.append("inner init")
def prepare(name, bases, **kw):
    log.append("prepare")
    return {}
class PrepareGet:
    def __get__(self, instance, owner):
        log.append("prepare_get")
        return prepare
class Prepared(Meta):
    __prepare__ = PrepareGet()
class Entries:
    def __mro_entries__(self, bases):
        log.append("entries")
        return (B,)
real = __build_class__
def builder(func, name, *bases, **kwds):
    return real(func, name, *bases, **kwds)

def made(f):
    log.clear()
    try: r = type(f()).__name__
    except TypeError as e: r = str(e)
    return r, list(log)

def check():
    made_log = ["set_name a", ("init_subclass", {}), ("init", {})]
    assert_eq(made(lambda: Meta("T", (B,), {"a": D()})), ("Meta", made_log))
    assert_eq(made(lambda: Meta("T", (B,), {"a": D()}, k=1)), ("Meta", ["set_name a", ("init_subclass", {"k": 1}), ("init", {"k": 1})]))
    assert_eq(made(lambda: type.__call__(Meta, "T", (B,), {"a": D()})), ("Meta", made_log))
    assert_eq(made(lambda: Ret("T", (), {})), ("__init__() should return None, not 'int'", []))
    assert_eq(made(lambda: Inner("T", (), {})), ("Inner", ["outer", "inner init"]))
    ns = {"Prepared": Prepared, "Entries": Entries, "D": D, "__builtins__": dict(vars(builtins), __build_class__=builder)}
    log.clear()
    exec("class C(Entries(), metaclass=Prepared, k=2):\n    a = D()", ns)
    assert_eq((type(ns["C"]).__name__, ns["C"].__bases__ == (B,)), ("Prepared", True))
    assert_eq(log, ["entries", "prepare_get", "prepare", "set_name a", ("init_subclass", {"k": 2}), ("init", {"k": 2})])

check()
def nested():
    check()
nested()
