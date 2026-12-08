# spec: PLS-315 14.8, 10.2.1, 10.3
# description: Raising an exception class, or naming one as the cause, calls
# the class with no arguments; an __init__ supplied by a descriptor, property,
# static method or callable instance runs then, and an exception it raises or
# a value other than None it returns replaces the raise.
from harness import *
log = []
class Call:
    def __init__(self, f): self.f = f
    def __call__(self, *args, **kwargs): return self.f(*args, **kwargs)
class Dsc:
    def __init__(self, f): self.f = f
    def __get__(self, obj, owner): return self.f.__get__(obj, owner)
forms = [
    Dsc,
    lambda f: property(lambda self: lambda *args: f(self, *args)),
    lambda f: staticmethod(lambda *args: f(None, *args)),
    lambda f: Call(lambda *args: f(None, *args)),
]
def boom(self, *args): raise KeyError("in init")
def caught(body):
    try: body()
    except BaseException as e: return type(e).__name__, type(e.__cause__).__name__, type(e.__context__).__name__
def check():
    for w in forms:
        E = type("E", (Exception,), {"__init__": w(lambda self, *args: log.append(args))})
        R = type("R", (Exception,), {"__init__": w(boom)})
        N = type("N", (Exception,), {"__init__": w(lambda self, *args: 5)})
        del log[:]
        def plain(): raise E
        def cause(): raise ValueError from E
        def both(): raise E from E
        def context():
            try: raise KeyError
            except KeyError: raise E
        def generator():
            yield 1
            raise E
        assert_eq((caught(plain), caught(cause), caught(both), caught(context), caught(lambda: list(generator()))),
                  (("E", "NoneType", "NoneType"), ("ValueError", "E", "NoneType"), ("E", "E", "NoneType"), ("E", "NoneType", "KeyError"),
                   ("E", "NoneType", "NoneType")))
        assert_eq(log, [()] * 6)
        def raising(): raise R
        def raising_cause(): raise ValueError from R
        def returning(): raise N
        assert_eq((caught(raising), caught(raising_cause), caught(returning)),
                  (("KeyError", "NoneType", "NoneType"), ("KeyError", "NoneType", "NoneType"), ("TypeError", "NoneType", "NoneType")))
check()
def local():
    check()
local()
