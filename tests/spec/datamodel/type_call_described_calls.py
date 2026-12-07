# spec: PLS-315 20.2.5, 10.2.1
# description: type.__call__(cls, ...) and a metaclass __call__ delegating to
# it read a descriptor __new__ through its Python __get__, call the result,
# then read a descriptor __init__ through its __get__ with the new instance
# and call that with the arguments, also after a Python __new__; a non-None
# __init__ result raises TypeError and an error from __get__ propagates.
from harness import *
log = []
class GetNew:
    def __get__(self, inst, owner):
        log.append("get new")
        return lambda cls, *a, **k: super(owner, cls).__new__(cls)
class GetInit:
    def __get__(self, inst, owner):
        log.append(("get init", type(inst).__name__))
        def init(*a, **k):
            log.append(("init", a, k))
        return init
class Returns:
    def __get__(self, inst, owner):
        return lambda *a, **k: 5
class Raises:
    def __get__(self, inst, owner):
        raise KeyError("get")
class Meta(type):
    def __call__(cls, *a, **k):
        return type.__call__(cls, *a, **k)

def made(call):
    log.clear()
    try:
        return type(call()).__name__, list(log)
    except (TypeError, KeyError) as e:
        return repr(e), list(log)

def check():
    for base in (object, Exception):
        class C(base):
            __new__ = GetNew()
            __init__ = GetInit()
        class N(base):
            __new__ = GetNew()
        class R(base):
            __new__ = GetNew()
            __init__ = Returns()
        class M(base, metaclass=Meta):
            __new__ = GetNew()
            __init__ = GetInit()
        ran = ["get new", ("get init", "C"), ("init", (), {})]
        assert_eq(made(lambda: C()), ("C", ran))
        assert_eq(made(lambda: type.__call__(C)), ("C", ran))
        assert_eq(made(lambda: type.__call__(C, 1, k=2)), ("C", ["get new", ("get init", "C"), ("init", (1,), {"k": 2})]))
        assert_eq(made(lambda: type.__call__(N, 1)), ("N", ["get new"]))
        assert_eq(made(lambda: type.__call__(R)), ("TypeError(\"__init__() should return None, not 'int'\")", ["get new"]))
        assert_eq(made(lambda: M(3)), ("M", ["get new", ("get init", "M"), ("init", (3,), {})]))
        for init, after in ((GetInit(), ("init", (1,), {"k": 2})), (Returns(), None), (Raises(), None)):
            class P(base):
                def __new__(cls, *a, **k):
                    log.append("new")
                    return super().__new__(cls)
                __init__ = init
            expected = (("P", ["new", ("get init", "P"), after]) if after else
                        ("TypeError(\"__init__() should return None, not 'int'\")", ["new"]) if type(init) is Returns else
                        ("KeyError('get')", ["new"]))
            assert_eq(made(lambda: type.__call__(P, 1, k=2)), expected)
            assert_eq(made(lambda: P(1, k=2)), expected)

check()
def nested():
    check()
nested()
