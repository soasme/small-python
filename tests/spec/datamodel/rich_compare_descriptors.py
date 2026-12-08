# spec: PLS-315 7.2.4, 7.2.5, 7.3.2, 10.3, 19.3.23, 19.3.26, 19.3.34
# description: containers, lookups, ordering builtins and a sentinel
# iterator compare items with RichCompare, so an __eq__, __lt__ or __gt__
# that is a descriptor's Python __get__, a property or a staticmethod
# gives the callable, read once per comparison; NotImplemented from it
# turns to the other operand's reflected method, and a getter's error
# propagates.
from harness import *
log = []
class D:
    def __init__(self, n, r): self.n = n; self.r = r
    def __get__(self, o, t):
        log.append(("get", self.n))
        return lambda other: (log.append((self.n, type(other).__name__)), self.r(o, other))[1]
def eqv(a, b): return NotImplemented if isinstance(b, str) else getattr(a, "v", None) == getattr(b, "v", b)
def ltv(a, b): return getattr(a, "v", 0) < getattr(b, "v", b)
class C:
    def __init__(self, v): self.v = v
    __eq__ = D("eq", eqv); __lt__ = D("lt", ltv); __gt__ = D("gt", lambda a, b: getattr(a, "v", 0) > getattr(b, "v", b))
    __hash__ = lambda s: hash(s.v)
class P:
    def __init__(self, v): self.v = v
    __eq__ = property(lambda s: (lambda o: (log.append("peq"), s.v == getattr(o, "v", o))[1]))
    __lt__ = property(lambda s: (lambda o: (log.append("plt"), s.v < getattr(o, "v", o))[1]))
    __hash__ = lambda s: hash(s.v)
class Bad:
    __eq__ = property(lambda s: 1 / 0)
    __hash__ = lambda s: 1
class A:
    __eq__ = D("a", lambda s, o: NotImplemented); __hash__ = lambda s: 1
    __lt__ = D("alt", lambda s, o: NotImplemented)
class B:
    __eq__ = D("b", lambda s, o: True); __hash__ = lambda s: 1
    __gt__ = D("bgt", lambda s, o: True)
class K:
    def __init__(self, v): self.v = v
    __lt__ = D("klt", ltv)
    __gt__ = property(lambda s: (lambda o: (log.append("kgt"), s.v > o.v)[1]))
class Sk:
    def __init__(self, v): self.v = v
    __lt__ = staticmethod(lambda o: (log.append("slt"), True)[1])
def run(f):
    try: r = f()
    except Exception as e: r = type(e).__name__
    taken = list(log); log.clear()
    return r, taken
def forms(k):
    a, b, c2 = k(1), k(2), k(1)
    return [run(f) for f in (
        lambda: c2 in [b, a], lambda: "x" in [a], lambda: k(9) in (a, b), lambda: [b, a].index(c2),
        lambda: [a, b, a].count(c2), lambda: (lambda l: (l.remove(c2), len(l))[1])([b, a]),
        lambda: max(a, b).v, lambda: min([b, a]).v, lambda: [x.v for x in sorted([b, a, k(0)])],
        lambda: {a: 1}[c2], lambda: c2 in {a}, lambda: [a, b] == [c2, b], lambda: (a,) == (c2,),
        lambda: len(list(iter([b, a, b].pop, c2))), lambda: range(3).count(a), lambda: c2 in {0: a}.values(),
        lambda: len(dict.fromkeys([a, c2])), lambda: len({a, c2}))]
def check():
    g, e = ('get', 'eq'), ('eq', 'C')
    assert_eq(forms(C), [
        (True, [g, e, g, e]), (False, [g, ('eq', 'str')]), (False, [g, e, g, e]), (1, [g, e, g, e]),
        (2, [g, e, g, e, g, e]), (1, [g, e, g, e]), (2, [('get', 'gt'), ('gt', 'C')]), (1, [('get', 'lt'), ('lt', 'C')]),
        ([0, 1, 2], [('get', 'lt'), ('lt', 'C'), ('get', 'lt'), ('lt', 'C')]), (1, [g, e]), (True, [g, e]),
        (True, [g, e]), (True, [g, e]), (1, [g, e, g, e]), (1, [g, ('eq', 'int'), g, ('eq', 'int'), g, ('eq', 'int')]),
        (True, [g, e]), (1, [g, e]), (1, [g, e])])
    assert_eq(forms(P), [
        (True, ['peq', 'peq']), (False, ['peq']), (False, ['peq', 'peq']), (1, ['peq', 'peq']),
        (2, ['peq', 'peq', 'peq']), (1, ['peq', 'peq']), (2, ['plt']), (1, ['plt']), ([0, 1, 2], ['plt', 'plt']),
        (1, ['peq']), (True, ['peq']), (True, ['peq']), (True, ['peq']), (1, ['peq', 'peq']),
        (1, ['peq', 'peq', 'peq']), (True, ['peq']), (1, ['peq']), (1, ['peq'])])
    for f in (lambda: Bad() in [1], lambda: {Bad(): 1}[Bad()], lambda: [Bad()].index(2)):
        assert_eq(run(f), ('ZeroDivisionError', []))
    a, b = A(), B()
    ab = [('get', 'a'), ('a', 'B'), ('get', 'b'), ('b', 'A')]
    assert_eq(run(lambda: b in [a]), (True, ab))
    assert_eq(run(lambda: a in [b]), (True, [('get', 'b'), ('b', 'A')]))
    assert_eq(run(lambda: [a].index(b)), (0, ab))
    assert_eq(run(lambda: {a: 1}.get(b)), (1, ab))
    assert_eq(run(lambda: [a] == [b]), (True, ab))
    assert_eq(run(lambda: (a, b).count(b)), (2, ab))
    assert_eq(run(lambda: list(iter([a, b].pop, A()))), ([], ab))
    assert_eq(run(lambda: [type(x).__name__ for x in sorted([b, a])]), (['A', 'B'], [('get', 'alt'), ('alt', 'B'), ('get', 'bgt'), ('bgt', 'A')]))
    assert_eq(run(lambda: type(max(b, a)).__name__), ('TypeError', []))
    assert_eq(run(lambda: max([3, 1, 2], key=K).__class__), (int, ['kgt', 'kgt']))
    assert_eq(run(lambda: min([3, 1, 2], key=K)), (1, [('get', 'klt'), ('klt', 'K'), ('get', 'klt'), ('klt', 'K')]))
    assert_eq(run(lambda: min([3, 1, 2], key=Sk)), (2, ['slt', 'slt']))
check()
def local():
    check()
local()
