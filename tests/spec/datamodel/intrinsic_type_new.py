# spec: PLS-315 19.2, 20.1, 28.1, 28.4, 28.6
# description: function, method and cell define their own __new__, which
# checks its first argument as the built-in classes' do and then creates the
# object as calling the class does; object.__init__ therefore accepts extra
# arguments for their instances.
from harness import *

def f(x): return x + 1
Function, Method = type(f), type(f.__get__(1))
Cell = type((lambda x: lambda: x)(0).__closure__[0])
for cls in (Function, Method, Cell):
    assert_true("__new__" in cls.__dict__)
    assert_eq(cls.__new__.__qualname__, cls.__name__ + ".__new__")
assert_eq(Function.__new__(Function, f.__code__, {})(2), 3)
assert_eq(Method.__new__(Method, f, 5)(), 6)
assert_eq((Cell.__new__(Cell, 3).cell_contents, type(Cell.__new__(Cell)).__name__), (3, "cell"))
assert_eq(f.__init__(1, 2), None)
for call, message in ((lambda: Function.__new__(), "function.__new__(): not enough arguments"),
                      (lambda: Function.__new__(1), "function.__new__(X): X is not a type object (int)"),
                      (lambda: Method.__new__(int), "method.__new__(int): int is not a subtype of method"),
                      (lambda: Function.__new__(Function), "function() missing required argument 'code' (pos 1)"),
                      (lambda: Method.__new__(Method, 1, 2), "first argument must be callable"),
                      (lambda: Cell.__new__(Cell, 1, 2), "cell expected at most 1 argument, got 2"),
                      (lambda: Cell.__new__(Cell, x=1), "cell() takes no keyword arguments")):
    assert_eq(str(assert_raises(TypeError, call)), message)
