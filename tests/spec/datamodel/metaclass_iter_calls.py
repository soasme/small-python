# spec: PLS-315 7.7.1, 7.7.3, 19.3.23
# description: Iterating a class calls its metaclass's Python __iter__,
# which may be a generator function, loop or raise: list(), tuple(), set(),
# sorted(), sum(), max(), unpacking, a starred display, a for statement and
# comprehensions and iter(), inside functions as at module level; iter() of a
# class whose metaclass has a Python __getitem__ or a descriptor __iter__
# uses them; a metaclass without __iter__ leaves the class not iterable.
from harness import *

class Meta(type):
    def __iter__(cls):
        for i in range(cls.n): yield i
class K(metaclass=Meta):
    n = 3
class Bad(metaclass=Meta):
    n = None
class Plain(metaclass=type('Empty', (type,), {})): pass

def failure(f):
    try: f()
    except TypeError as e: return str(e)

def iterations():
    out = [list(K), tuple(K), set(K), sorted(K, reverse=True), sum(K), max(K), [*K], [x * 2 for x in K], {x for x in K}, list(x for x in K)]
    a, b, c = K
    out.append((a, b, c))
    for x in K: out.append(x)
    out += [failure(lambda: list(Bad)), failure(lambda: [x for x in Plain])]
    return out

expected = [[0, 1, 2], (0, 1, 2), {0, 1, 2}, [2, 1, 0], 3, 2, [0, 1, 2], [0, 2, 4], {0, 1, 2}, [0, 1, 2], (0, 1, 2), 0, 1, 2,
            "'NoneType' object cannot be interpreted as an integer", "'Empty' object is not iterable"]
assert_eq(iterations(), expected)
module = [list(K), [x for x in K], [*K]]
for x in K: module.append(x)
assert_eq(module, [[0, 1, 2], [0, 1, 2], [0, 1, 2], 0, 1, 2])

class Items(type):
    def __getitem__(cls, i):
        if i > 1: raise IndexError
        return i * 10
class Get:
    def __get__(self, inst, owner):
        return lambda: iter("ab")
class Described(type):
    __iter__ = Get()
def iters():
    return [list(iter(K)), next(iter(K)), list(iter(Items("I", (), {}))), list(iter(Described("D", (), {}))),
            failure(lambda: iter(Plain))]
assert_eq(iters(), [[0, 1, 2], 0, [0, 10], ["a", "b"], "'Empty' object is not iterable"])
assert_eq(list(iter(K)), [0, 1, 2])
