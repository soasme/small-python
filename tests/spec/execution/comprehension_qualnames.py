# spec: PLS-315 16.3, 16.7
# description: A list, set or dict comprehension adds nothing to the
# qualified names of the lambdas and generator expressions within it, in a
# function, a class body and a module, and in a generic definition's
# bases, where the definition's type parameters add nothing either; directly
# within an annotation scope of a class body it is named <listcomp>,
# <setcomp> or <dictcomp>. A generator expression in a generic class's
# bases names the type parameters for the class.
from harness import *

names = []
def keep(f):
    names.append(f.__qualname__)
    return type("K", (), {})

def outer():
    plain = [lambda: 0 for _ in (1,)][0], {k: lambda: 0 for k in (1,)}[1], [[lambda: 0 for _ in (1,)][0] for _ in (1,)][0]
    class H[T](keep(lambda: 0), keep(x for x in ()), *[keep(lambda: 1) for _ in (1,)]): pass
    def f[T](a=[keep(lambda: 0) for _ in (1,)], b=keep((lambda: 0) for _ in ())): pass
    return [g.__qualname__ for g in plain], H.__qualname__

assert_eq(outer(), (["outer.<locals>.<lambda>"] * 3, "outer.<locals>.H"))

class C:
    a = [lambda: 0 for _ in (1,)][0]
    def m(self): return [lambda: 0 for _ in (1,)][0]
    class D[T](*[keep(lambda: 0) for _ in (1,)]): pass
    class E[T](*{keep(lambda: 0): 1 for _ in (1,)}): pass
    class S[T](*{keep(lambda: 0) for _ in (1,)}): pass
    def n[T](a=[keep(lambda: 0) for _ in (1,)]): pass
    type A[T] = [lambda: 0 for _ in (1,)]
    x: [lambda: 0 for _ in (1,)][0]

class G[T](keep(x for x in ()), *[keep(lambda: 0) for _ in (1,)]): pass

assert_eq(names, ["outer.<locals>.<lambda>", "outer.<locals>.<genexpr>", "outer.<locals>.<lambda>",
                  "outer.<locals>.<lambda>", "outer.<locals>.<genexpr>",
                  "C.<listcomp>.<lambda>", "C.<dictcomp>.<lambda>", "C.<setcomp>.<lambda>", "C.<lambda>",
                  "<genexpr>", "<lambda>"])
assert_eq((C.a.__qualname__, C().m().__qualname__, [lambda: 0 for _ in (1,)][0].__qualname__),
          ("C.<lambda>", "C.m.<locals>.<lambda>", "<lambda>"))
assert_eq(C.A.__value__[0].__qualname__, "C.<generic parameters of A>.<listcomp>.<lambda>")
assert_eq(C.__annotate__(1)["x"].__qualname__, "C.<listcomp>.<lambda>")
assert_eq(G.__bases__[0].__name__, "K")
