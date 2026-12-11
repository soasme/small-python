# spec: PLS-315 7.5.1, 22.1.5, 23.1.5, 27.1.6, 27.1.8
# description: A built-in function's flag argument (keepends, signed, strict) is converted by ToBoolean in parameter order, calling a Python __bool__ or __len__ in the running program; to_bytes converts its length by __index__ first, there too.
from harness import *

calls = []
class Flag:
    def __init__(self, value):
        self.value = value
    def __bool__(self):
        calls.append(self.value)
        return self.value
class Sized:
    def __len__(self):
        return 1
class Failing:
    def __bool__(self):
        raise KeyError("flag")
class Wrong:
    def __bool__(self):
        return 1

assert_eq("a\nb".splitlines(Flag(True)), ["a\n", "b"])
assert_eq("a\nb".splitlines(keepends=Sized()), ["a\n", "b"])
assert_eq(b"a\nb".splitlines(Flag(False)), [b"a", b"b"])
assert_eq(bytearray(b"a\nb").splitlines(keepends=Flag(True)), [bytearray(b"a\n"), bytearray(b"b")])
assert_eq(list(zip([1], [2], strict=Flag(True))), [(1, 2)])
assert_eq(list(map(len, ["ab"], strict=Sized())), [2])
assert_eq((-3).to_bytes(1, signed=Flag(True)), b"\xfd")
assert_eq(int.from_bytes(b"\xff", signed=Flag(True)), -1)
assert_eq(calls, [True, False, True, True, True, True])
assert_raises(KeyError, lambda: "a".splitlines(Failing()))
assert_raises(KeyError, lambda: zip([1], strict=Failing()))
assert_eq(str(assert_raises(TypeError, lambda: b"a".splitlines(Wrong()))), "Wrong.__bool__() must return a bool, not int")

def message(call):
    try:
        call()
    except Exception as e:
        return type(e).__name__ + ": " + str(e)
assert_eq(message(lambda: (3).to_bytes(-1, 5, signed=Failing())), "ValueError: length cannot be negative")
assert_eq(message(lambda: (3).to_bytes(1, 5, signed=Failing())), "TypeError: to_bytes() argument 'byteorder' must be str, not int")
assert_eq(message(lambda: (3).to_bytes(1, "x", signed=Failing())), "KeyError: 'flag'")
assert_eq(message(lambda: (3).to_bytes(-1, "x")), "ValueError: length cannot be negative")
assert_eq(message(lambda: int.from_bytes(b"a", 5, signed=Failing())), "TypeError: from_bytes() argument 'byteorder' must be str, not int")
assert_eq(message(lambda: int.from_bytes(b"a", "x", signed=Failing())), "KeyError: 'flag'")
class Plain:
    pass
class Listed(list):
    pass
assert_eq(["a\nb".splitlines(Plain()), "a\nb".splitlines(keepends=Listed())], [["a\n", "b"], ["a", "b"]])

steps = []
class Width:
    def __index__(self):
        steps.append("index")
        return 2
    def __bool__(self):
        steps.append("bool")
        return True
width = Width()
assert_eq([(-5).to_bytes(width, "big", signed=width), (5).to_bytes(width, byteorder="little", signed=width), (5).to_bytes(length=Width())],
          [b"\xff\xfb", b"\x05\x00", b"\x00\x05"])
assert_eq(steps, ["index", "bool", "index", "bool", "index"])
steps.clear()
assert_raises(TypeError, lambda: (5).to_bytes(Width(), 5, signed=Width()))
assert_raises(ValueError, lambda: (5).to_bytes(Width(), "bad", signed=Width()))
assert_eq(steps, ["index", "index", "bool"])
