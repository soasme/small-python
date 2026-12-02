# spec: PLS-315 7.3.2, 7.3.3, 20.6, 20.7
# description: A special method that is a staticmethod is called without the
# object, one that is a classmethod with the object's class, a callable
# instance that is no descriptor by its own __call__, and another object's
# bound method with that object, by the
# builtins, operators and statements that look it up on the type: truth,
# len(), in, calls, __index__, int(), float(), format(), str(), repr(),
# comparisons and sorting, reflected and in-place operators, unary
# operators, round(), next(), iteration and reversed(), with, bytes(),
# hashing in sets and dicts, ==, subscripts, a dict subclass's __missing__,
# dir(), isinstance(), a base's __mro_entries__, __class_getitem__, await
# and a buffer's __buffer__.
from harness import *

log = []
def w(tag, value):
    log.append(tag)
    return value

class Fn:
    def __init__(self, body): self.body = body
    def __call__(self, *a):
        log.append("Fn")
        return self.body(*a)
    def bound(self, *a):
        log.append("bound")
        return self.body(*a)

def kinds(name, body):
    """The class whose name is a staticmethod of body, the one whose name
    is a classmethod of body called with its class as cls, and the one
    whose name is a callable instance calling body."""
    def cm(cls, *a):
        log.append(cls.__name__)
        return body(*a)
    return type("S", (), {name: staticmethod(body)}), type("C", (), {name: classmethod(cm)}), type("I", (), {name: Fn(body)}), type("B", (), {name: Fn(body).bound})

def run(name, body, use):
    out = []
    for cls in kinds(name, body):
        del log[:]
        try: value = use(cls)
        except Exception as e: value = (type(e).__name__, str(e))
        out.append((value, log[:]))
    return out

def with_value(o):
    with o as v:
        return v

def iadd(o):
    o += 1
    return o

def awaited(o):
    async def f(): return await o
    try: f().send(None)
    except StopIteration as e: return e.value

def missing(name, body):
    out = []
    for kind in (staticmethod, classmethod, Fn, lambda f: Fn(f).bound):
        f = body if kind is not classmethod else (lambda cls, k: w(cls.__name__, body(k)))
        D = type("D", (dict,), {name: kind(f)})
        del log[:]
        out.append((D()[5], log[:]))
    return out

def checked(name, body):
    out = []
    for kind in (staticmethod, classmethod, Fn, lambda f: Fn(f).bound):
        f = body if kind is not classmethod else (lambda cls, x: w(cls.__name__, body(x)))
        M = type("M", (type,), {name: kind(f)})
        del log[:]
        out.append((isinstance(1, M("K", (), {})), log[:]))
    return out

def entries(body):
    out = []
    for cls in kinds("__mro_entries__", body):
        del log[:]
        class T(cls()): pass
        out.append(([b.__name__ for b in T.__bases__], log[:]))
    return out

def main():
    return [
        run("__bool__", lambda: w("b", False), lambda C: (bool(C()), not C(), 1 if C() else 2)),
        run("__len__", lambda: w("l", 3), lambda C: (len(C()), bool(C()))),
        run("__contains__", lambda x: w("c", x == 3), lambda C: (3 in C(), 4 not in C())),
        run("__call__", lambda *a: w("k", a), lambda C: C()(1, 2)),
        run("__index__", lambda: w("i", 1), lambda C: ([10, 20][C()], hex(C()), range(5)[C()])),
        run("__int__", lambda: w("n", 4), lambda C: int(C())),
        run("__float__", lambda: w("f", 1.5), lambda C: float(C())),
        run("__format__", lambda spec: w("F", "F" + spec), lambda C: (format(C(), "x"), f"{C():y}")),
        run("__str__", lambda: w("s", "S"), lambda C: (str(C()), f"{C()}")),
        run("__repr__", lambda: w("r", "R"), lambda C: (repr(C()), f"{C()!r}", repr([C()]))),
        run("__lt__", lambda x: w("<", True), lambda C: (C() < 1, 1 > C(), len(sorted([C(), C()])))),
        run("__radd__", lambda x: w("+", x), lambda C: 1 + C()),
        run("__iadd__", lambda x: w("+=", x), lambda C: iadd(C())),
        run("__neg__", lambda: w("-", "neg"), lambda C: -C()),
        run("__round__", lambda *a: w("o", a), lambda C: (round(C()), round(C(), 2))),
        run("__next__", lambda: w("x", 7), lambda C: (next(C()), next(C(), 9))),
        run("__iter__", lambda: w("t", iter([1, 2])), lambda C: (list(C()), [x for x in C()], sum(C()), max(C()))),
        run("__reversed__", lambda: w("v", iter([3])), lambda C: list(reversed(C()))),
        run("__enter__", lambda: w("e", "in"), lambda C: with_value(C())),
        run("__bytes__", lambda: w("y", b"by"), lambda C: bytes(C())),
        run("__hash__", lambda: w("h", 1), lambda C: (hash(C()), len({C()}), C() in {1: 2})),
        run("__eq__", lambda x: w("=", True), lambda C: (C() == 1, 1 == C(), C() != 1, [C()] == [1], C() in [1])),
        run("__getitem__", lambda k: w("g", k), lambda C: (C()[1], C()[1:2])),
        run("__dir__", lambda: w("d", ["b", "a"]), lambda C: dir(C())),
        run("__class_getitem__", lambda k: w("G", k.__name__), lambda C: C[int]),
        run("__await__", lambda: w("a", iter([])), lambda C: awaited(C())),
        run("__buffer__", lambda f: w("u", memoryview(b"xy")), lambda C: (bytes(C()), bytearray(C()), b"-".join([C()]), b"z" + C())),
        missing("__missing__", lambda k: w("m", k * 2)),
        checked("__instancecheck__", lambda x: w("I", True)),
        entries(lambda bases: w("M", (int,))),
    ]

assert_eq(main(), [[((False, True, 2), ['b', 'b', 'b']), ((False, True, 2), ['C', 'b', 'C', 'b', 'C', 'b']), ((False, True, 2), ['Fn', 'b', 'Fn', 'b', 'Fn', 'b']), ((False, True, 2), ['bound', 'b', 'bound', 'b', 'bound', 'b'])], [((3, True), ['l', 'l']), ((3, True), ['C', 'l', 'C', 'l']), ((3, True), ['Fn', 'l', 'Fn', 'l']), ((3, True), ['bound', 'l', 'bound', 'l'])], [((True, True), ['c', 'c']), ((True, True), ['C', 'c', 'C', 'c']), ((True, True), ['Fn', 'c', 'Fn', 'c']), ((True, True), ['bound', 'c', 'bound', 'c'])], [((1, 2), ['k']), ((1, 2), ['C', 'k']), ((1, 2), ['Fn', 'k']), ((1, 2), ['bound', 'k'])], [((20, '0x1', 1), ['i', 'i', 'i']), ((20, '0x1', 1), ['C', 'i', 'C', 'i', 'C', 'i']), ((20, '0x1', 1), ['Fn', 'i', 'Fn', 'i', 'Fn', 'i']), ((20, '0x1', 1), ['bound', 'i', 'bound', 'i', 'bound', 'i'])], [(4, ['n']), (4, ['C', 'n']), (4, ['Fn', 'n']), (4, ['bound', 'n'])], [(1.5, ['f']), (1.5, ['C', 'f']), (1.5, ['Fn', 'f']), (1.5, ['bound', 'f'])], [(('Fx', 'Fy'), ['F', 'F']), (('Fx', 'Fy'), ['C', 'F', 'C', 'F']), (('Fx', 'Fy'), ['Fn', 'F', 'Fn', 'F']), (('Fx', 'Fy'), ['bound', 'F', 'bound', 'F'])], [(('S', 'S'), ['s', 's']), (('S', 'S'), ['C', 's', 'C', 's']), (('S', 'S'), ['Fn', 's', 'Fn', 's']), (('S', 'S'), ['bound', 's', 'bound', 's'])], [(('R', 'R', '[R]'), ['r', 'r', 'r']), (('R', 'R', '[R]'), ['C', 'r', 'C', 'r', 'C', 'r']), (('R', 'R', '[R]'), ['Fn', 'r', 'Fn', 'r', 'Fn', 'r']), (('R', 'R', '[R]'), ['bound', 'r', 'bound', 'r', 'bound', 'r'])], [((True, True, 2), ['<', '<', '<']), ((True, True, 2), ['C', '<', 'C', '<', 'C', '<']), ((True, True, 2), ['Fn', '<', 'Fn', '<', 'Fn', '<']), ((True, True, 2), ['bound', '<', 'bound', '<', 'bound', '<'])], [(1, ['+']), (1, ['C', '+']), (1, ['Fn', '+']), (1, ['bound', '+'])], [(1, ['+=']), (1, ['C', '+=']), (1, ['Fn', '+=']), (1, ['bound', '+='])], [('neg', ['-']), ('neg', ['C', '-']), ('neg', ['Fn', '-']), ('neg', ['bound', '-'])], [(((), (2,)), ['o', 'o']), (((), (2,)), ['C', 'o', 'C', 'o']), (((), (2,)), ['Fn', 'o', 'Fn', 'o']), (((), (2,)), ['bound', 'o', 'bound', 'o'])], [((7, 7), ['x', 'x']), ((7, 7), ['C', 'x', 'C', 'x']), ((7, 7), ['Fn', 'x', 'Fn', 'x']), ((7, 7), ['bound', 'x', 'bound', 'x'])], [(([1, 2], [1, 2], 3, 2), ['t', 't', 't', 't']), (([1, 2], [1, 2], 3, 2), ['C', 't', 'C', 't', 'C', 't', 'C', 't']), (([1, 2], [1, 2], 3, 2), ['Fn', 't', 'Fn', 't', 'Fn', 't', 'Fn', 't']), (([1, 2], [1, 2], 3, 2), ['bound', 't', 'bound', 't', 'bound', 't', 'bound', 't'])], [([3], ['v']), ([3], ['C', 'v']), ([3], ['Fn', 'v']), ([3], ['bound', 'v'])], [(('TypeError', "'S' object does not support the context manager protocol (missed __exit__ method)"), []), (('TypeError', "'C' object does not support the context manager protocol (missed __exit__ method)"), []), (('TypeError', "'I' object does not support the context manager protocol (missed __exit__ method)"), []), (('TypeError', "'B' object does not support the context manager protocol (missed __exit__ method)"), [])], [(b'by', ['y']), (b'by', ['C', 'y']), (b'by', ['Fn', 'y']), (b'by', ['bound', 'y'])], [((1, 1, False), ['h', 'h', 'h']), ((1, 1, False), ['C', 'h', 'C', 'h', 'C', 'h']), ((1, 1, False), ['Fn', 'h', 'Fn', 'h', 'Fn', 'h']), ((1, 1, False), ['bound', 'h', 'bound', 'h', 'bound', 'h'])], [((True, True, False, True, True), ['=', '=', '=', '=', '=']), ((True, True, False, True, True), ['C', '=', 'C', '=', 'C', '=', 'C', '=', 'C', '=']), ((True, True, False, True, True), ['Fn', '=', 'Fn', '=', 'Fn', '=', 'Fn', '=', 'Fn', '=']), ((True, True, False, True, True), ['bound', '=', 'bound', '=', 'bound', '=', 'bound', '=', 'bound', '='])], [((1, slice(1, 2, None)), ['g', 'g']), ((1, slice(1, 2, None)), ['C', 'g', 'C', 'g']), ((1, slice(1, 2, None)), ['Fn', 'g', 'Fn', 'g']), ((1, slice(1, 2, None)), ['bound', 'g', 'bound', 'g'])], [(['a', 'b'], ['d']), (['a', 'b'], ['C', 'd']), (['a', 'b'], ['Fn', 'd']), (['a', 'b'], ['bound', 'd'])], [('int', ['G']), ('int', ['C', 'G']), ('int', ['Fn', 'G']), ('int', ['bound', 'G'])], [(None, ['a']), (None, ['C', 'a']), (None, ['Fn', 'a']), (None, ['bound', 'a'])], [((b'xy', bytearray(b'xy'), b'xy', b'zxy'), ['u', 'u', 'u', 'u']), ((b'xy', bytearray(b'xy'), b'xy', b'zxy'), ['C', 'u', 'C', 'u', 'C', 'u', 'C', 'u']), ((b'xy', bytearray(b'xy'), b'xy', b'zxy'), ['Fn', 'u', 'Fn', 'u', 'Fn', 'u', 'Fn', 'u']), ((b'xy', bytearray(b'xy'), b'xy', b'zxy'), ['bound', 'u', 'bound', 'u', 'bound', 'u', 'bound', 'u'])], [(10, ['m']), (10, ['m', 'D']), (10, ['Fn', 'm']), (10, ['bound', 'm'])], [(True, ['I']), (True, ['I', 'M']), (True, ['Fn', 'I']), (True, ['bound', 'I'])], [(['int'], ['M']), (['int'], ['C', 'M']), (['int'], ['Fn', 'M']), (['int'], ['bound', 'M'])]])
