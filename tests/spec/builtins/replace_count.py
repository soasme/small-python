# spec: PLS-315 23.1.6, 7.5.4
# description: replace checks old and new before converting count with __index__, given by position or keyword, in the running program.
from harness import *

class Count:
    def __index__(self):
        return 2
class Failing:
    def __index__(self):
        raise KeyError("count")

assert_eq("aaa".replace("a", "b", Count()), "bba")
assert_eq("aaa".replace("a", "b", count=Count()), "bba")
assert_eq(str.replace("aaa", "a", "b", count=Count()), "bba")
assert_eq(b"aaa".replace(b"a", b"b", Count()), b"bba")
assert_eq(bytearray(b"aaa").replace(memoryview(b"a"), b"b", count=Count()), bytearray(b"bba"))
assert_raises(KeyError, lambda: "aaa".replace("a", "b", Failing()))
assert_eq(str(assert_raises(TypeError, lambda: "aaa".replace("a", 5, Failing()))), "replace() argument 2 must be str, not int")
assert_eq(str(assert_raises(TypeError, lambda: "aaa".replace(5, "b", count=Failing()))), "replace() argument 1 must be str, not int")
assert_eq(str(assert_raises(TypeError, lambda: b"aa".replace("a", b"b", Failing()))), "a bytes-like object is required, not 'str'")
assert_eq(str(assert_raises(TypeError, lambda: "aaa".replace("a", "b", None))), "'NoneType' object cannot be interpreted as an integer")
