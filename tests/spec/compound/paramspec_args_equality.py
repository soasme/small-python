# spec: PLS-315 29.4
# description: P.args and P.kwargs are equal to another of the same kind
# with an equal origin, never to the other kind, and are unhashable:
# hash() raises TypeError and they cannot be set members or dict keys.
from harness import *

def f[**P](): pass
def g[**Q](): pass
P, = f.__type_params__
Q, = g.__type_params__
assert_eq((P.args == P.args, P.args == type(P.args)(P), P.args == Q.args), (True, True, False))
assert_eq((P.kwargs == P.kwargs, P.args == P.kwargs, P.args != P.kwargs), (True, False, True))
for value, name in ((P.args, "ParamSpecArgs"), (P.kwargs, "ParamSpecKwargs")):
    assert_is(type(value).__hash__, None)
    e = assert_raises(TypeError, hash, value)
    assert_eq(str(e), f"unhashable type: 'typing.{name}'")
    assert_raises(TypeError, set, [value])
    assert_raises(TypeError, dict.fromkeys, [value])
