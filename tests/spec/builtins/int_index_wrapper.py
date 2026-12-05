# spec: PLS-315 28.7
# description: int.__index__ is a slot wrapper: bound or unbound it takes no
# operands beyond the instance ("expected 0 arguments, got k") and no
# keywords ("wrapper __index__() takes no keyword arguments"); without an
# instance, or with one of another type, the descriptor reports it.
from harness import *

assert_eq(type(int.__dict__["__index__"]).__name__, "wrapper_descriptor")
assert_eq((5).__index__(), 5)
assert_eq((True.__index__(), type(True.__index__())), (1, int))
for call, message in ((lambda: (1).__index__(2), "expected 0 arguments, got 1"),
                      (lambda: (1).__index__(2, 3), "expected 0 arguments, got 2"),
                      (lambda: int.__index__(1, 2), "expected 0 arguments, got 1"),
                      (lambda: (1).__index__(x=1), "wrapper __index__() takes no keyword arguments"),
                      (lambda: int.__index__(), "descriptor '__index__' of 'int' object needs an argument"),
                      (lambda: int.__index__("a"), "descriptor '__index__' requires a 'int' object but received a 'str'")):
    assert_eq(str(assert_raises(TypeError, call)), message)
