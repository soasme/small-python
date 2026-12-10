# spec: PLS-315 21.3.6, 7.5.4
# description: The Unicode error constructors convert start and end with __index__, keeping the given objects in args, from a class call, a subclass's super().__init__, or __init__ called again.
from harness import *

class Index:
    def __init__(self, value):
        self.value = value
    def __index__(self):
        return self.value
class Wrong:
    def __index__(self):
        return "x"
class Failing:
    def __index__(self):
        raise KeyError("index")
class Own(UnicodeDecodeError):
    def __init__(self, *args):
        super().__init__(*args)
        self.extra = 1

e = UnicodeEncodeError("a", "abc", Index(1), Index(2), "r")
assert_eq([type(e.args[2]), type(e.args[3]), e.start, e.end], [Index, Index, 1, 2])
e = UnicodeDecodeError("a", bytearray(b"abc"), 0, Index(2), "r")
assert_eq([e.end, e.object], [2, b"abc"])
e = UnicodeTranslateError("abc", Index(1), 2, "r")
assert_eq([type(e.args[1]), e.start, e.encoding], [Index, 1, None])
e = Own("a", b"abc", Index(1), 2, "r")
assert_eq([e.start, e.extra, type(e.args[2])], [1, 1, Index])
e.__init__("b", b"xyz", Index(0), Index(3), "s")
assert_eq([e.start, e.end, e.encoding], [0, 3, "b"])
assert_eq(UnicodeEncodeError.__new__(UnicodeEncodeError, "a", "abc", Index(1), 2, "r").start, 0)
assert_eq(str(assert_raises(TypeError, lambda: UnicodeEncodeError("a", "abc", Wrong(), 2, "r"))), "Wrong.__index__() must return an int, not str")
assert_raises(KeyError, lambda: UnicodeEncodeError("a", "abc", Failing(), 2, "r"))
assert_raises(OverflowError, lambda: UnicodeEncodeError("a", "abc", Index(2 ** 70), 2, "r"))
assert_eq(str(assert_raises(TypeError, lambda: UnicodeEncodeError("a", "abc", Index(1), 2, 5))), "argument 5 must be str, not int")
