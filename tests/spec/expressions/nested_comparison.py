# spec: PLS-315 9.6, 25.5.3, 26, 26.6
# description: Equality of nested lists, tuples, dicts and mapping proxies recurses as deep as the stack allows, then raises RecursionError.
from harness import *

def nest(make, depth):
    value = None
    for _ in range(depth):
        value = make(value)
    return value

# Nesting far past the recursion limit still compares, through read-only
# mapping proxies too.
mappingproxy = type(type.__dict__)
for make, depth in ((lambda x: [x], 5000), (lambda x: (x,), 5000), (lambda x: {"k": x}, 5000), (lambda x: [1, x], 5000),
                    (lambda x: mappingproxy({"k": x}), 2000), (lambda x: [mappingproxy({"k": x})], 2000)):
    assert nest(make, depth) == nest(make, depth)
    assert not (nest(make, depth) != nest(make, depth))
    assert nest(make, depth) != nest(make, depth - 1)

# Sets compare their elements through lookup, which nests as deep.
a = b = frozenset()
for _ in range(2000):
    a = frozenset({a}); b = frozenset({b})
assert a == b and not (a != b)
for _ in range(100000):
    a = frozenset({a}); b = frozenset({b})
try:
    a == b
    raise AssertionError("no RecursionError")
except RecursionError:
    pass

# Comparing two self-containing values never ends; it raises.
a = []; a.append(a)
b = []; b.append(b)
try:
    a == b
    raise AssertionError("no RecursionError")
except RecursionError:
    pass
d = {}; d[0] = d
e = {}; e[0] = e
try:
    d == e
    raise AssertionError("no RecursionError")
except RecursionError:
    pass
assert a == a and d == d
