# spec: PLS-315 7.4.4, 19.2, 22.1.1
# description: int() and str() refuse more positional arguments than they
# take, counting keyword arguments among those given, whether called or
# reached through __new__.
from harness import *

for call, message in ((lambda: int(1, 2, 3), "int expected at most 2 arguments, got 3"),
                      (lambda: int(1, 2, 3, x=1), "int() takes at most 2 arguments (4 given)"),
                      (lambda: int.__new__(int, 1, 2, 3, x=1, y=2), "int() takes at most 2 arguments (5 given)"),
                      (lambda: str(1, 2, 3, 4, x=1), "str() takes at most 3 arguments (5 given)"),
                      (lambda: str.__new__(str, 1, 2, 3, 4, x=1), "str() takes at most 3 arguments (5 given)")):
    assert_eq(str(assert_raises(TypeError, call)), message)
