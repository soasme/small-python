# spec: PLS-315 7.3.2, 7.8.3, 7.7.1, 14.5
# description: A special method that a __slots__ member holds is read
# through the member and called without the instance by in, iter(), a
# call of the instance, with, format() and an f-string, and hex(), oct(),
# bin() and chr(); a held bound method keeps its own self, and the
# callee's exception propagates.
from harness import *

log = []

class K:
    __slots__ = ('__contains__', '__iter__', '__call__', '__enter__', '__exit__', '__format__', '__index__')

class Owner:
    def enter(self):
        for _ in range(2): pass
        log.append(("enter", type(self).__name__))
        return "E"

def held(name, result):
    def f(*args):
        for _ in range(2): pass
        log.append((name, len(args)))
        if result == "raise": raise KeyError(name)
        return result() if callable(result) else result
    return f

def shown(f):
    del log[:]
    try: return f(), log[:]
    except KeyError as e: return "KeyError", str(e), log[:]

def within(k):
    with k as v:
        log.append(("body", v))
    return "done"

def main():
    k = K()
    k.__contains__ = held("contains", 0); k.__iter__ = held("iter", lambda: iter([7])); k.__call__ = held("call", 9)
    k.__enter__ = Owner().enter; k.__exit__ = held("exit", False); k.__format__ = held("format", "F"); k.__index__ = held("index", 65)
    bad = K()
    bad.__contains__ = held("contains", "raise")
    return [shown(lambda: 1 in k), shown(lambda: 1 not in k), shown(lambda: next(iter(k))), shown(lambda: k(1, 2)),
            shown(lambda: within(k)), shown(lambda: format(k, "x")), shown(lambda: f"{k:y}"),
            shown(lambda: (hex(k), oct(k), bin(k), chr(k))), shown(lambda: 2 in bad)]

assert_eq(main(), [(False, [('contains', 1)]), (True, [('contains', 1)]), (7, [('iter', 0)]), (9, [('call', 2)]), ('done', [('enter', 'Owner'), ('body', 'E'), ('exit', 3)]), ('F', [('format', 1)]), ('F', [('format', 1)]), (('0x41', '0o101', '0b1000001', 'A'), [('index', 0), ('index', 0), ('index', 0), ('index', 0)]), ('KeyError', "'contains'", [('contains', 1)])])
