# spec: PLS-315 21.4, 28.7
# description: Exception group methods check their instance, then refuse keywords and other argument counts; __new__ counts its arguments and leaves keywords to __init__.
from harness import *

group = ExceptionGroup("a", [ValueError()])
Base = BaseExceptionGroup

def message(call):
    return str(assert_raises(TypeError, call))

assert_eq(message(lambda: Base.split(1, x=1)), "descriptor 'split' for 'BaseExceptionGroup' objects doesn't apply to a 'int' object")
assert_eq(message(lambda: Base.derive()), "unbound method BaseExceptionGroup.derive() needs an argument")
assert_eq(message(lambda: Base.__str__(1)), "descriptor '__str__' requires a 'BaseExceptionGroup' object but received a 'int'")
assert_eq(message(lambda: group.split(ValueError, x=1)), "BaseExceptionGroup.split() takes no keyword arguments")
assert_eq(message(lambda: group.subgroup(x=1)), "BaseExceptionGroup.subgroup() takes no keyword arguments")
assert_eq(message(lambda: Base.derive(group, 1, 2)), "BaseExceptionGroup.derive() takes exactly one argument (2 given)")
assert_eq(message(lambda: group.__str__(x=1)), "wrapper __str__() takes no keyword arguments")
assert_eq(message(lambda: group.__repr__(1)), "expected 0 arguments, got 1")
assert_eq(message(lambda: ExceptionGroup("a", [ValueError()], zz=1)), "ExceptionGroup() takes no keyword arguments")
assert_eq(message(lambda: ExceptionGroup("a", zz=1)), "BaseExceptionGroup.__new__() takes exactly 2 arguments (1 given)")
assert_eq(Base.__new__(Base, "a", [ValueError()], zz=1).args[0], "a")

class Keyed(ExceptionGroup):
    def __init__(self, message, exceptions, **extra):
        super().__init__(message, exceptions)
        self.extra = extra
assert_eq(Keyed("a", [ValueError()], zz=1).extra, {"zz": 1})
