# spec: PLS-315 20.5.1, 20.5.2
# description: property getters, setters and deleters of any callable
# kind (an instance whose __call__ is a descriptor, staticmethod,
# classmethod or property, a class with a metaclass __call__, a plain
# class, a staticmethod object) are called with the instance on every
# read, write and delete path, and as special methods; a special method's
# property may return such a callable.
from harness import *

log = []
class Get:
    def __get__(self, o, t):
        log.append(("get", type(o).__name__))
        return lambda *a: ("got", len(a))
class Inst:
    __call__ = Get()
class S:
    __call__ = staticmethod(lambda *a: ("static", len(a)))
class K:
    __call__ = classmethod(lambda cls, *a: ("cls", cls.__name__, len(a)))
class P:
    @property
    def __call__(self): return lambda *a: ("prop", len(a))
class Plain:
    def __call__(self, *a): return ("plain", len(a))
class M(type):
    def __call__(cls, *a): return ("meta", len(a))
class Meta(metaclass=M): pass
class Cls:
    def __init__(self, *a): self.n = len(a)
    def __index__(self): return 2

def run(f):
    try: r = f()
    except Exception as e: r = type(e).__name__
    if isinstance(r, Cls): r = ("Cls", r.n)
    out = (r, list(log)); log.clear(); return out

out = []
for g in [Inst(), S(), K(), P(), Plain(), Meta, Cls, staticmethod(lambda *a: ("sm", len(a))), Plain().__call__]:
    class C:
        p = property(g, g, g)
    class D(C):
        @property
        def p(self): return super().p
    class MP(type):
        q = property(g)
    class E(metaclass=MP): pass
    c = C()
    def assign(): c.p = 1
    def delete(): del c.p
    for f in (lambda: c.p, lambda: getattr(c, "p"), lambda: hasattr(c, "p"), lambda: C.p.__get__(c, C), lambda: D().p, lambda: E.q,
              assign, delete, lambda: setattr(c, "p", 1), lambda: delattr(c, "p"), lambda: C.p.__set__(c, 2), lambda: C.p.__delete__(c)):
        out.append(run(f))
for g in [Inst(), S(), K(), P(), Plain(), Meta, staticmethod(lambda *a: 4), Plain().__call__]:
    class H:
        __len__ = property(g)
        __bool__ = property(g)
        __str__ = property(lambda self, g=g: lambda: repr(g(self)))
    out.append([run(lambda: len(H())), run(lambda: bool(H())), run(lambda: str(H()))])
for r in [Inst(), S(), K(), P(), Plain(), Meta, staticmethod(lambda: 9), Cls]:
    class R:
        __len__ = property(lambda self, r=r: r)
        __index__ = property(lambda self, r=r: r)
    out.append([run(lambda: len(R())), run(lambda: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9][R()])])

expected = [(('got', 1), [('get', 'Inst')]),
 (('got', 1), [('get', 'Inst')]),
 (True, [('get', 'Inst')]),
 (('got', 1), [('get', 'Inst')]),
 (('got', 1), [('get', 'Inst')]),
 (('got', 1), [('get', 'Inst')]),
 (None, [('get', 'Inst')]),
 (None, [('get', 'Inst')]),
 (None, [('get', 'Inst')]),
 (None, [('get', 'Inst')]),
 (None, [('get', 'Inst')]),
 (None, [('get', 'Inst')]),
 (('static', 1), []),
 (('static', 1), []),
 (True, []),
 (('static', 1), []),
 (('static', 1), []),
 (('static', 1), []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (('cls', 'K', 1), []),
 (('cls', 'K', 1), []),
 (True, []),
 (('cls', 'K', 1), []),
 (('cls', 'K', 1), []),
 (('cls', 'K', 1), []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (('prop', 1), []),
 (('prop', 1), []),
 (True, []),
 (('prop', 1), []),
 (('prop', 1), []),
 (('prop', 1), []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (('plain', 1), []),
 (('plain', 1), []),
 (True, []),
 (('plain', 1), []),
 (('plain', 1), []),
 (('plain', 1), []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (('meta', 1), []),
 (('meta', 1), []),
 (True, []),
 (('meta', 1), []),
 (('meta', 1), []),
 (('meta', 1), []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (('Cls', 1), []),
 (('Cls', 1), []),
 (True, []),
 (('Cls', 1), []),
 (('Cls', 1), []),
 (('Cls', 1), []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (('sm', 1), []),
 (('sm', 1), []),
 (True, []),
 (('sm', 1), []),
 (('sm', 1), []),
 (('sm', 1), []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (('plain', 1), []),
 (('plain', 1), []),
 (True, []),
 (('plain', 1), []),
 (('plain', 1), []),
 (('plain', 1), []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 (None, []),
 [('TypeError', [('get', 'Inst')]), ('TypeError', [('get', 'Inst')]), ("('got', 1)", [('get', 'Inst')])],
 [('TypeError', []), ('TypeError', []), ("('static', 1)", [])],
 [('TypeError', []), ('TypeError', []), ("('cls', 'K', 1)", [])],
 [('TypeError', []), ('TypeError', []), ("('prop', 1)", [])],
 [('TypeError', []), ('TypeError', []), ("('plain', 1)", [])],
 [('TypeError', []), ('TypeError', []), ("('meta', 1)", [])],
 [('TypeError', []), ('TypeError', []), ('4', [])],
 [('TypeError', []), ('TypeError', []), ("('plain', 1)", [])],
 [('TypeError', [('get', 'Inst')]), ('TypeError', [('get', 'Inst')])],
 [('TypeError', []), ('TypeError', [])],
 [('TypeError', []), ('TypeError', [])],
 [('TypeError', []), ('TypeError', [])],
 [('TypeError', []), ('TypeError', [])],
 [('TypeError', []), ('TypeError', [])],
 [(9, []), (9, [])],
 [(2, []), ('TypeError', [])]]
assert_eq(out, expected)
