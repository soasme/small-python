# spec: PLS-315 26, 26.4
# description: A dict view's &, |, - and ^ take any iterable operand on
# either side, a mapping, instance or class: the view's operator runs unless
# the operand's class (or metaclass) defines a Python method of it, and
# x |= view keeps a Python __ior__ and a dict's update. Python __iter__,
# __hash__ and __eq__ run in iteration order.
from harness import *

log = []
class H:
    def __init__(self, v): self.v = v
    def __hash__(self):
        log.append(("h", self.v)); return hash(self.v)
    def __eq__(self, o):
        log.append(("e", self.v)); return isinstance(o, H) and o.v == self.v
class It:
    def __iter__(self):
        log.append("iter"); return iter([H(1), H(9)])
class Bare: pass
class Or(It):
    def __or__(self, o): log.append("or"); return "OR"
    def __ror__(self, o): log.append("ror"); return "ROR"
class Decl(It):
    def __or__(self, o): log.append("or"); return NotImplemented
class IOr(It):
    def __ior__(self, o): log.append("ior"); return "IOR"
class Meta(type):
    def __iter__(cls): log.append("miter"); return iter([H(2)])
class M(metaclass=Meta): pass
class MOr(type):
    def __ror__(cls, o): log.append("mror"); return "MROR"
    def __iter__(cls): return iter([])
class MO(metaclass=MOr): pass
class DSub(dict):
    def __ror__(self, o): log.append("dror"); return "DROR"
class Plain(dict): pass
class NI:
    def __or__(self, o): return NotImplemented
    def __sub__(self, o): return NotImplemented

def shown(v):
    if isinstance(v, set): return sorted(x.v if isinstance(x, H) else (x[0].v, x[1]) for x in v)
    return v

def run(f):
    d = {H(1): 0, H(2): 0}
    del log[:]
    try: v = shown(f(d))
    except Exception as e: v = (type(e).__name__, str(e))
    return v, log[:]

def ior(d, x):
    y = x
    y |= d.keys()
    return y

def isub(d, x):
    y = d.keys()
    y -= x
    return y

def main():
    cases = [
        lambda d: d.keys() | {H(3): 1}, lambda d: {H(3): 1} | d.keys(),
        lambda d: d.keys() - {H(1): 1}, lambda d: {H(2): 0} & d.keys(),
        lambda d: d.items() | {(H(1), 0): 1},
        lambda d: d.keys() | It(), lambda d: It() | d.keys(), lambda d: It() - d.keys(),
        lambda d: d.keys() & It(), lambda d: d.keys() | Bare(), lambda d: Bare() ^ d.keys(),
        lambda d: d.keys() | Or(), lambda d: Or() | d.keys(),
        lambda d: d.keys() | Decl(), lambda d: Decl() | d.keys(),
        lambda d: d.keys() | M, lambda d: M | d.keys(), lambda d: M - d.keys(),
        lambda d: d.keys() | int, lambda d: int | d.keys(),
        lambda d: MO | d.keys(), lambda d: d.keys() | MO,
        lambda d: d.keys() | DSub(), lambda d: DSub({H(5): 0}) | d.keys(),
        lambda d: set(Plain({H(6): 0})), lambda d: {*Plain({H(6): 0})},
        lambda d: d.keys() | None, lambda d: None | d.keys(),
        lambda d: d.keys() - [H(1)], lambda d: (x for x in [H(2)]) & d.keys(),
        lambda d: NI() | d.keys(), lambda d: NI() - d.items(),
    ]
    out = [run(f) for f in cases]
    for x in ({H(7): 1}, It(), IOr(), M, Decl(), [H(1)]):
        out.append((run(lambda d: ior(d, x)), run(lambda d: isub(d, x))))
    return out

assert_eq(main(), [([1, 2, 3], [('h', 3)]), ([1, 2, 3], [('h', 3), ('h', 1), ('h', 2)]), ([2], [('h', 1), ('h', 1), ('e', 1)]), ([2], [('h', 2), ('h', 2), ('e', 2), ('h', 2)]), ([(1, 0), (2, 0)], [('h', 1), ('h', 1), ('h', 2), ('e', 1)]), ([1, 2, 9], ['iter', ('h', 1), ('e', 1), ('h', 9)]), ([1, 2, 9], ['iter', ('h', 1), ('h', 9), ('h', 1), ('e', 1), ('h', 2)]), ([9], ['iter', ('h', 1), ('h', 9), ('h', 1), ('e', 1), ('h', 2)]), ([1], ['iter', ('h', 1), ('e', 1), ('h', 1), ('h', 9)]), (('TypeError', "'Bare' object is not iterable"), []), (('TypeError', "'Bare' object is not iterable"), []), ([1, 2, 9], ['iter', ('h', 1), ('e', 1), ('h', 9)]), ('OR', ['or']), ([1, 2, 9], ['iter', ('h', 1), ('e', 1), ('h', 9)]), ([1, 2, 9], ['or', 'iter', ('h', 1), ('h', 9), ('h', 1), ('e', 1), ('h', 2)]), ([1, 2], ['miter', ('h', 2), ('e', 2)]), ([1, 2], ['miter', ('h', 2), ('h', 1), ('h', 2), ('e', 2)]), ([], ['miter', ('h', 2), ('h', 1), ('h', 2), ('e', 2)]), (('TypeError', "'type' object is not iterable"), []), (('TypeError', "'type' object is not iterable"), []), ([1, 2], [('h', 1), ('h', 2)]), ([1, 2], []), ([1, 2], []), ([1, 2, 5], [('h', 5), ('h', 5), ('h', 1), ('h', 2)]), ([6], [('h', 6), ('h', 6)]), ([6], [('h', 6), ('h', 6)]), (('TypeError', "'NoneType' object is not iterable"), []), (('TypeError', "'NoneType' object is not iterable"), []), ([2], [('h', 1), ('e', 1)]), ([2], [('h', 2), ('e', 2), ('h', 2)]), (('TypeError', "'NI' object is not iterable"), []), (('TypeError', "'NI' object is not iterable"), []), ((('TypeError', 'object is not iterable'), []), ([1, 2], [('h', 7)])), (([1, 2, 9], ['iter', ('h', 1), ('h', 9), ('h', 1), ('e', 1), ('h', 2)]), ([2], ['iter', ('h', 1), ('e', 1), ('h', 9)])), (('IOR', ['ior']), ([2], ['iter', ('h', 1), ('e', 1), ('h', 9)])), (([1, 2], ['miter', ('h', 2), ('h', 1), ('h', 2), ('e', 2)]), ([1], ['miter', ('h', 2), ('e', 2)])), (([1, 2, 9], ['or', 'iter', ('h', 1), ('h', 9), ('h', 1), ('e', 1), ('h', 2)]), ([2], ['iter', ('h', 1), ('e', 1), ('h', 9)])), (([1, 2], [('h', 1), ('h', 1), ('e', 1), ('h', 2)]), ([2], [('h', 1), ('e', 1)]))])
