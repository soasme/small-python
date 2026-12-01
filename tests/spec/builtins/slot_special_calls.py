# spec: PLS-315 7.5.7, 7.3.2, 26.1
# description: A special method held in a __slots__ member is read from the
# instance's slot and called without the instance: hash() and a dict, set,
# tuple or in that hashes the instance, len(), bool() and not, and the repr
# of a list holding it call the held function, or a held method with its
# own self, in order; its exception propagates, and an emptied slot is no
# method again.
from harness import *

log = []

class K:
    __slots__ = ('__hash__', '__len__', '__repr__', '__bool__')

class Owner:
    def h(self):
        log.append("m")
        return 7

def held(tag, value):
    def f():
        for _ in range(2): pass
        log.append(tag)
        if value is None: raise KeyError(tag)
        return value
    return f

def shown(f):
    del log[:]
    try: return f(), log[:]
    except Exception as e: return type(e).__name__, str(e), log[:]

def main():
    k = K()
    k.__hash__, k.__len__, k.__repr__, k.__bool__ = held("h", 5), held("l", 3), held("r", "R"), held("b", False)
    out = [shown(lambda: hash(k)), shown(lambda: len({k: 1, 5: 2})), shown(lambda: len({k})), shown(lambda: hash((k, k)) == hash((5, 5))),
           shown(lambda: k in {1: 2}), shown(lambda: len(k)), shown(lambda: repr([k, k])), shown(lambda: (bool(k), not k))]
    k.__hash__ = Owner().h
    out.append(shown(lambda: (hash(k), {k: 0}[k])))
    k.__hash__ = held("x", None)
    out.append(shown(lambda: {k: 0}))
    del k.__hash__
    out.append(shown(lambda: hash(k)))
    return out

assert_eq(main(), [(5, ['h']),
                   (2, ['h']),
                   (1, ['h']),
                   (True, ['h', 'h']),
                   (False, ['h']),
                   (3, ['l']),
                   ('[R, R]', ['r', 'r']),
                   ((False, True), ['b', 'b']),
                   ((7, 0), ['m', 'm', 'm']),
                   ('KeyError', "'x'", ['x']),
                   ('TypeError', "unhashable type: 'K'", [])])
