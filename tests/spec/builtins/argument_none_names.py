# spec: PLS-315 5.2.6, 23.5.7, 22.3.2, 24.1, 20.1.3
# description: Argument type errors name None as None; bytes comparison methods decline other types; float.__pow__ refuses a modulus; object.__ne__ negates __eq__.
from harness import *

def message(call):
    return str(assert_raises(TypeError, call))

assert_eq(message(lambda: Exception().add_note(None)), "add_note() argument must be str, not None")
assert_eq(message(lambda: format(1, None)), "format() argument 2 must be str, not None")
assert_eq(message(lambda: (1).__format__(None)), "__format__() argument must be str, not None")
assert_eq(message(lambda: object.__format__([], 1)), "__format__() argument must be str, not int")
assert_eq(message(lambda: type("A", None, {})), "type.__new__() argument 2 must be tuple, not None")
assert_eq(message(lambda: compile("1", "f", None)), "compile() argument 'mode' must be str, not None")
assert_eq(message(lambda: (1).to_bytes(1, None)), "to_bytes() argument 'byteorder' must be str, not None")
assert_eq(message(lambda: UnicodeEncodeError(None, "a", 0, 1, "r")), "argument 1 must be str, not None")
assert_eq(message(lambda: sentinel(None)), "sentinel() argument 1 must be str, not None")
def generic[T](): pass
assert_eq(message(lambda: type(generic.__type_params__[0])(None)), "typevar() argument 'name' must be str, not None")
assert_eq(message(lambda: super(None)), "super() argument 1 must be a type, not NoneType")

class B(bytes):
    pass
assert_eq([b"a".__eq__(bytearray(b"a")), b"a".__ne__("a"), b"a".__lt__(memoryview(b"b"))], [NotImplemented] * 3)
assert_eq([b"a".__eq__(B(b"a")), b"a" == bytearray(b"a"), b"a" < bytearray(b"b"), b"a" != memoryview(b"a")], [True, True, True, False])

class F(float):
    pass
for call in (lambda: (1.5).__pow__(2, 3), lambda: (1.5).__pow__("a", 3), lambda: (1.5).__rpow__(2, 3), lambda: F(1.5).__pow__(2, 1)):
    assert_eq(message(call), "pow() 3rd argument not allowed unless all arguments are integers")
assert_eq([(1.5).__pow__(2, None), (1.5).__rpow__("a", None)], [2.25, NotImplemented])

class Truth:
    def __init__(self, value):
        self.value = value
    def __bool__(self):
        return self.value
class Answer:
    def __init__(self, result):
        self.result = result
    def __eq__(self, other):
        return self.result
plain = object()
assert_eq([object.__ne__(Answer(Truth(True)), 1), Answer(Truth(False)).__ne__(1), Answer(0).__ne__(1)], [False, True, True])
assert_eq([Answer(NotImplemented).__ne__(1), plain.__ne__(plain), plain.__ne__(1)], [NotImplemented, False, NotImplemented])
assert_eq(message(lambda: Answer(Truth(1)).__ne__(1)), "Truth.__bool__() must return a bool, not int")
