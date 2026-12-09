# spec: PLS-315 26.1, 7.3.5, 7.3.8, 7.3.9, 9.3.2, 9.3.5
# description: An instance namespace or globals dict holding a key of a str
# subclass with its own __eq__ calls that __eq__, the stored key on the left,
# when an attribute or a name of the same hash is read, bound or deleted:
# a true answer finds the binding and keeps the stored key, a false one
# misses it; reads by getattr and hasattr, stores and deletes do the same.
from harness import *
log = []
out = []
class N(str):
    def __eq__(self, o):
        log.append(("eq", str(self), type(o).__name__))
        return str.__eq__(self, o)
    __hash__ = str.__hash__
class F(str):
    def __eq__(self, o):
        log.append(("feq", str(self)))
        return False
    __hash__ = str.__hash__
def step(tag, f):
    try: r = f()
    except Exception as e: r = type(e).__name__
    out.append((tag, r, list(log))); log.clear()
class C: pass
o = C(); setattr(o, N("a"), 1); log.clear()
step("read", lambda: o.a)
step("getattr", lambda: getattr(o, "a"))
step("hasattr", lambda: hasattr(o, "a"))
step("miss", lambda: getattr(o, "b", None))
def store(): o.a = 2; return [(type(k).__name__, v) for k, v in vars(o).items()]
step("store", store)
def delete(): del o.a; return list(vars(o))
step("delete", delete)
p = C(); setattr(p, F("a"), 1); log.clear()
step("false read", lambda: getattr(p, "a", "miss"))
def fstore(): p.a = 2; return sorted((type(k).__name__, v) for k, v in vars(p).items())
step("false store", fstore)
g = {N("w"): 5}; log.clear()
step("global read", lambda: eval("w", g))
step("global store", lambda: (exec("w = 6", g), [(type(k).__name__, v) for k, v in g.items() if k == "w"])[1])
step("global del", lambda: (exec("del w", g), [k for k in g if k == "w"])[1])
def make():
    ns = {N("v"): 7}
    exec("def f(): return v", ns)
    return ns["f"]
f = make(); log.clear()
step("function global", f)
expected = [('read', 1, [('eq', 'a', 'str')]),
 ('getattr', 1, [('eq', 'a', 'str')]),
 ('hasattr', True, [('eq', 'a', 'str')]),
 ('miss', None, []),
 ('store', [('N', 2)], [('eq', 'a', 'str')]),
 ('delete', [], [('eq', 'a', 'str')]),
 ('false read', 'miss', [('feq', 'a')]),
 ('false store', [('F', 1), ('str', 2)], [('feq', 'a')]),
 ('global read', 5, [('eq', 'w', 'str')]),
 ('global store', [('N', 6)], [('eq', 'w', 'str'), ('eq', 'w', 'str')]),
 ('global del', [], [('eq', 'w', 'str')]),
 ('function global', 7, [('eq', 'v', 'str')])]
assert_eq(out, expected)
