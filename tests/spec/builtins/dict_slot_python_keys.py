# spec: PLS-315 7.3.8, 7.3.9, 19.3.11
# description: dict's __setitem__ and __delitem__ called as methods, on a
# dict or through dict.__setitem__ on a subclass, run a key's Python
# __hash__ and __eq__; deleting a missing key raises KeyError with the
# key, and a __hash__ that raises or returns a non-int stops the call.
# An int key whose hash matches a stored key runs that key's __eq__.
# delattr with a str subclass name whose __hash__ and __eq__ are
# Python code removes the binding from a namespace holding such a key.
from harness import *

log = []
class K:
    def __init__(self, tag): self.tag = tag
    def __hash__(self): log.append("hash"); return 1
    def __eq__(self, other): log.append("eq"); return isinstance(other, K) and other.tag == self.tag
class D(dict): pass
class Bad:
    def __init__(self, hashed): self.hashed = hashed
    def __hash__(self):
        log.append("hash")
        if self.hashed is None: raise ValueError("no hash")
        return self.hashed

def run(f):
    try: r = f()
    except KeyError as e: r = ("KeyError", [k.tag for k in e.args])
    except Exception as e: r = (type(e).__name__, str(e))
    out = (r, sorted(set(log))); log.clear(); return out

d = {}
out = [run(lambda: d.__setitem__(K("a"), 1)), run(lambda: d.__setitem__(K("a"), 2)), run(lambda: list(d.values())),
       run(lambda: d.__setitem__(K("b"), 3)), run(lambda: d.__delitem__(K("a"))), run(lambda: [(k.tag, v) for k, v in d.items()]),
       run(lambda: d.__delitem__(K("z")))]
s = D()
out += [run(lambda: d.__setitem__(Bad(None), 5)), run(lambda: d.__delitem__(Bad("x"))), run(lambda: len(d))]
out += [run(lambda: dict.__setitem__(s, K("c"), 4)), run(lambda: dict.__delitem__(s, K("c"))), run(lambda: len(s))]

class N(str):
    def __hash__(self): log.append("hash"); return str.__hash__(self)
    def __eq__(self, other): log.append("eq"); return str.__eq__(self, other)
class C: pass
o = C()
o.a = 1
vars(o)[N("b")] = 2
log.clear()
out += [run(lambda: delattr(o, N("b"))), run(lambda: sorted(vars(o)))]

expected = [(None, ['hash']),
 (None, ['eq', 'hash']),
 ([2], []),
 (None, ['eq', 'hash']),
 (None, ['eq', 'hash']),
 ([('b', 3)], []),
 (('KeyError', ['z']), ['eq', 'hash']),
 (('ValueError', 'no hash'), ['hash']),
 (('TypeError', "cannot use 'Bad' as a dict key (__hash__ method should return an integer)"), ['hash']),
 (1, []),
 (None, ['hash']),
 (None, ['eq', 'hash']),
 (0, []),
 (None, ['eq', 'hash']),
 (['a'], [])]
assert_eq(out, expected)

e = {K("e"): 1}
log.clear()
assert_eq([run(lambda: e.__setitem__(1, 2)), run(lambda: e.__delitem__(1)), run(lambda: len(e))],
          [(None, ['eq']), (None, ['eq']), (1, [])])
