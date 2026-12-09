# spec: PLS-315 7.3.1, 7.3.5, 7.3.8, 7.3.9, 19.3.11, 26
# description: getattr, hasattr, setattr and delattr with a name of a str
# subclass with its own __hash__ or __eq__ hash it once for the class lookup
# and again for the instance or module namespace, call __eq__ on a hash
# match, discard errors of the class lookup, keep the name object as the
# stored key, and turn a KeyError of a store or deletion into AttributeError.
from harness import *
log = []
out = []
class N(str):
    def __hash__(self):
        log.append(("hash", str(self)))
        return str.__hash__(self)
    def __eq__(self, o):
        log.append(("eq", str(self), type(o).__name__))
        return str.__eq__(self, o)
class K(str):
    __hash__ = str.__hash__
    def __eq__(self, o):
        raise KeyError("eq")
class FirstFails(str):
    def __hash__(self):
        log.append("hash")
        if len(log) == 1: raise ValueError("first")
        return str.__hash__(self)
class Odd(str):
    def __hash__(self): return "x"
class HashKeyError(str):
    def __hash__(self): raise KeyError("hash")
class Raises(str):
    __hash__ = str.__hash__
    def __eq__(self, o): raise ValueError("eq")
def step(tag, f):
    log.clear()
    try: r = f()
    except Exception as e: r = (type(e).__name__, str(e))
    out.append((tag, r, list(log)))
class C: pass
class D:
    x = 1
class G:
    def __getattr__(self, name):
        log.append(("getattr", type(name).__name__))
        return 7
class P:
    @property
    def p(self): return 5
    @p.setter
    def p(self, v): log.append(("set", v))
class S:
    __slots__ = ("s",)
o = C()
step("set", lambda: setattr(o, N("a"), 1))
step("key", lambda: [type(k).__name__ for k in vars(o)])
step("get", lambda: getattr(o, N("a")))
step("has", lambda: hasattr(o, N("a")))
step("default", lambda: getattr(o, N("b"), 9))
step("del", lambda: delattr(o, N("a")))
step("del miss", lambda: delattr(o, N("a")))
step("first fails", lambda: (setattr(o, FirstFails("f"), 2), getattr(o, "f"))[1])
step("odd", lambda: setattr(o, Odd("a"), 1))
o.k = 1
def keyerror(f):
    try: f()
    except AttributeError as e: return (str(e), str(e.name), type(e.name).__name__, e.obj is o)
step("hash keyerror", lambda: keyerror(lambda: setattr(o, HashKeyError("h"), 1)))
step("set keyerror", lambda: keyerror(lambda: setattr(o, K("k"), 2)))
step("del keyerror", lambda: keyerror(lambda: delattr(o, K("k"))))
step("del miss details", lambda: keyerror(lambda: delattr(o, N("z"))))
step("class eq discarded", lambda: getattr(D(), Raises("x")))
step("fallback", lambda: getattr(G(), N("q")))
step("descriptor", lambda: getattr(P(), N("p")))
step("descriptor set", lambda: setattr(P(), N("p"), 6))
class Hooked:
    def __setattr__(self, n, v): object.__setattr__(self, n, v)
    def __delattr__(self, n): object.__delattr__(self, n)
h = Hooked()
def hooked():
    setattr(h, N("x"), 1)
    stored = [(type(k).__name__, v) for k, v in vars(h).items()]
    delattr(h, N("x"))
    return stored, list(vars(h))
out.append(("object setattr", hooked()))
s = S()
step("slot", lambda: (setattr(s, N("s"), 4), getattr(s, N("s")))[1])
step("no dict", lambda: setattr(s, N("t"), 4))
import harness
m = type(harness)("m")
step("module set", lambda: setattr(m, N("y"), 1))
step("module key", lambda: [type(k).__name__ for k in vars(m) if k == "y"])
step("module read", lambda: m.y)
step("module getattr", lambda: getattr(m, "y"))
def module_store(): m.y = 2; return [(type(k).__name__, v) for k, v in vars(m).items() if type(k) is not str]
step("module store", module_store)
expected = [
 ('set', None, [('hash', 'a'), ('hash', 'a')]),
 ('key', ['N'], []),
 ('get', 1, [('hash', 'a'), ('hash', 'a'), ('eq', 'a', 'N')]),
 ('has', True, [('hash', 'a'), ('hash', 'a'), ('eq', 'a', 'N')]),
 ('default', 9, [('hash', 'b'), ('hash', 'b')]),
 ('del', None, [('hash', 'a'), ('hash', 'a'), ('eq', 'a', 'N')]),
 ('del miss', ('AttributeError', "'C' object has no attribute 'a'"), [('hash', 'a'), ('hash', 'a')]),
 ('first fails', 2, ['hash', 'hash']),
 ('odd', ('TypeError', "cannot use 'Odd' as a dict key (__hash__ method should return an integer)"), []),
 ('hash keyerror', ("'C' object has no attribute 'h'", 'h', 'HashKeyError', True), []),
 ('set keyerror', ("'C' object has no attribute 'k'", 'k', 'K', True), []),
 ('del keyerror', ("'C' object has no attribute 'k'", 'k', 'K', True), []),
 ('del miss details', ("'C' object has no attribute 'z'", 'z', 'N', True), [('hash', 'z'), ('hash', 'z')]),
 ('class eq discarded', ('AttributeError', "'D' object has no attribute 'x'"), []),
 ('fallback', 7, [('hash', 'q'), ('hash', 'q'), ('getattr', 'N')]),
 ('descriptor', 5, [('hash', 'p'), ('eq', 'p', 'str')]),
 ('descriptor set', None, [('hash', 'p'), ('eq', 'p', 'str'), ('set', 6)]),
 ('object setattr', ([('N', 1)], [])),
 ('slot', 4, [('hash', 's'), ('eq', 's', 'str'), ('hash', 's'), ('eq', 's', 'str')]),
 ('no dict', ('AttributeError', "'S' object has no attribute 't' and no __dict__ for setting new attributes"), [('hash', 't')]),
 ('module set', None, [('hash', 'y'), ('hash', 'y')]),
 ('module key', ['N'], [('eq', 'y', 'str')]),
 ('module read', 1, [('eq', 'y', 'str')]),
 ('module getattr', 1, [('eq', 'y', 'str')]),
 ('module store', [('N', 2)], [('eq', 'y', 'str')]),
]
assert_eq(out, expected)
