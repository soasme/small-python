# spec: PLS-315 7.2.4, 7.3.2, 7.8.1
# description: A special method that a __slots__ member holds is read
# through the member and called without the instance: by ==, !=, binary,
# reflected and unary operators, a subscript, a subscript's index and
# isinstance(); a held bound method keeps its own self, and the callee's
# exception propagates.
from harness import *

log = []

class K:
    __slots__ = ('__eq__', '__ne__', '__add__', '__radd__', '__neg__', '__getitem__', '__index__', '__instancecheck__')

class Owner:
    def got(self, key):
        for _ in range(2): pass
        log.append(("got", type(self).__name__, key))
        return key * 2

def held(name, result):
    def f(*args):
        for _ in range(2): pass
        log.append((name, len(args)))
        if result == "raise": raise KeyError(name)
        return result
    return f

def shown(f):
    del log[:]
    try: return f(), log[:]
    except KeyError as e: return "KeyError", str(e), log[:]

def main():
    k = K()
    k.__eq__ = held("eq", True); k.__ne__ = held("ne", "NE"); k.__add__ = held("add", 5); k.__radd__ = held("radd", 6)
    k.__neg__ = held("neg", -1); k.__getitem__ = Owner().got; k.__index__ = held("index", 1)
    k.__instancecheck__ = held("check", 1)
    bad = K()
    bad.__add__ = held("add", "raise")
    return [shown(lambda: k == 3), shown(lambda: 3 == k), shown(lambda: k != 3), shown(lambda: k + 1), shown(lambda: 1 + k),
            shown(lambda: -k), shown(lambda: k[4]), shown(lambda: [10, 20][k]), shown(lambda: "abc"[k:]),
            shown(lambda: isinstance(2, k)), shown(lambda: bad + 1)]

assert_eq(main(), [(True, [('eq', 1)]), (True, [('eq', 1)]), ('NE', [('ne', 1)]), (5, [('add', 1)]), (6, [('radd', 1)]), (-1, [('neg', 0)]), (8, [('got', 'Owner', 4)]), (20, [('index', 0)]), ('bc', [('index', 0)]), (True, [('check', 1)]), ('KeyError', "'add'", [('add', 1)])])
