# spec: PLS-315 7.7.1, 7.3.2, 27.1.4
# description: An __iter__ that a property gives or a __slots__ member
# holds is read once and called by every consumer that iterates the
# instance: list(), tuple(), sorted(), sum(), str.join, comprehensions,
# for loops and the map, zip, enumerate and filter adapters. A read
# raising AttributeError leaves the sequence protocol of a class with
# __getitem__, else the "not iterable" TypeError; a result that is no
# iterator raises.
from harness import *

log = []

class S:
    __slots__ = ('__iter__',)

class P:
    @property
    def __iter__(self):
        for _ in range(2): pass
        log.append("get")
        return lambda: iter([3, 1])

class A:
    @property
    def __iter__(self):
        log.append("get")
        raise AttributeError("no")

class G(A):
    def __getitem__(self, i):
        if i > 1: raise IndexError(i)
        return i * 5

class N:
    @property
    def __iter__(self):
        log.append("get")
        return lambda: 5

def held():
    for _ in range(2): pass
    log.append("held")
    return iter([2, 4])

def shown(f):
    del log[:]
    try: return f(), log[:]
    except TypeError as e: return "TypeError", str(e), log[:]

def looped(o):
    r = []
    for x in o: r.append(x)
    return r

def main():
    s = S()
    s.__iter__ = held
    out = []
    for o in (s, P(), A(), G(), N()):
        out.append([shown(lambda: list(o)), shown(lambda: tuple(o)), shown(lambda: [x for x in o]), shown(lambda: sorted(o)),
                    shown(lambda: sum(o)), shown(lambda: "".join(map(str, o))), shown(lambda: looped(o)),
                    shown(lambda: list(enumerate(o))), shown(lambda: list(zip(o, "xy"))), shown(lambda: list(filter(None, o)))])
    return out

assert_eq(main(), [[([2, 4], ['held']), ((2, 4), ['held']), ([2, 4], ['held']), ([2, 4], ['held']), (6, ['held']), ('24', ['held']), ([2, 4], ['held']), ([(0, 2), (1, 4)], ['held']), ([(2, 'x'), (4, 'y')], ['held']), ([2, 4], ['held'])], [([3, 1], ['get']), ((3, 1), ['get']), ([3, 1], ['get']), ([1, 3], ['get']), (4, ['get']), ('31', ['get']), ([3, 1], ['get']), ([(0, 3), (1, 1)], ['get']), ([(3, 'x'), (1, 'y')], ['get']), ([3, 1], ['get'])], [('TypeError', "'A' object is not iterable", ['get']), ('TypeError', "'A' object is not iterable", ['get']), ('TypeError', "'A' object is not iterable", ['get']), ('TypeError', "'A' object is not iterable", ['get']), ('TypeError', "'A' object is not iterable", ['get']), ('TypeError', "'A' object is not iterable", ['get']), ('TypeError', "'A' object is not iterable", ['get']), ('TypeError', "'A' object is not iterable", ['get']), ('TypeError', "'A' object is not iterable", ['get']), ('TypeError', "'A' object is not iterable", ['get'])], [([0, 5], ['get']), ((0, 5), ['get']), ([0, 5], ['get']), ([0, 5], ['get']), (5, ['get']), ('05', ['get']), ([0, 5], ['get']), ([(0, 0), (1, 5)], ['get']), ([(0, 'x'), (5, 'y')], ['get']), ([5], ['get'])], [('TypeError', 'N.__iter__() must return an iterator, not int', ['get']), ('TypeError', 'N.__iter__() must return an iterator, not int', ['get']), ('TypeError', 'N.__iter__() must return an iterator, not int', ['get']), ('TypeError', 'N.__iter__() must return an iterator, not int', ['get']), ('TypeError', 'N.__iter__() must return an iterator, not int', ['get']), ('TypeError', 'N.__iter__() must return an iterator, not int', ['get']), ('TypeError', 'N.__iter__() must return an iterator, not int', ['get']), ('TypeError', 'N.__iter__() must return an iterator, not int', ['get']), ('TypeError', 'N.__iter__() must return an iterator, not int', ['get']), ('TypeError', 'N.__iter__() must return an iterator, not int', ['get'])]])
