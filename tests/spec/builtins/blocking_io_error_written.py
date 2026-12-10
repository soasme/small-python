# spec: PLS-315 21.3.4, 7.5.4
# description: BlockingIOError called itself takes a third argument that is a
# number as characters_written, keeping every argument in args; any other
# third argument, or a subclass's, is the filename as for OSError.
from harness import *

class Sub(BlockingIOError): pass
class Indexed:
    def __index__(self): return 4
e = BlockingIOError(1, "a", 5)
assert_eq((e.args, e.filename, e.characters_written, str(e)), ((1, "a", 5), None, 5, "[Errno 1] a"))
e = BlockingIOError(1, "a", 5, 6, "g")
assert_eq((e.args, e.filename, e.filename2, e.characters_written), ((1, "a", 5, 6, "g"), None, None, 5))
e = BlockingIOError(1, "a", True, 2)
assert_eq((e.args, e.characters_written), ((1, "a", True, 2), 1))
assert_eq(BlockingIOError(1, "a", Indexed()).characters_written, 4)
e = BlockingIOError(1, "a", Indexed(), 6, "g")
assert_eq((len(e.args), e.characters_written, BlockingIOError.__new__(BlockingIOError, 1, "a", Indexed()).characters_written), (5, 4, 4))
assert_eq([type(e.args[2]), type(BlockingIOError.__new__(BlockingIOError, 1, "a", Indexed()).args[2])], [Indexed, Indexed])
e = BlockingIOError(1, "a", "f", None, "g")
assert_eq((e.args, e.filename, e.filename2, str(e)), ((1, "a"), "f", "g", "[Errno 1] a: 'f' -> 'g'"))
e = Sub(1, "a", 5)
assert_eq((e.args, e.filename), ((1, "a"), 5))
assert_raises(AttributeError, lambda: e.characters_written)
e = BlockingIOError(1, "a", None, 6, "g")
assert_eq((e.args, e.filename, e.filename2), ((1, "a", None, 6, "g"), None, None))
for value, error, message in ((5.0, TypeError, "'float' object cannot be interpreted as an integer"),
                              (1j, TypeError, "'complex' object cannot be interpreted as an integer"),
                              (2 ** 70, ValueError, "cannot fit 'int' into an index-sized integer")):
    assert_eq(str(assert_raises(error, lambda: BlockingIOError(1, "a", value))), message)
again = next(code for code in range(1, 256) if type(OSError(code, "m")) is BlockingIOError)
e = OSError(again, "a", Indexed())
assert_eq([type(e), type(e.args[2]), e.characters_written], [BlockingIOError, Indexed, 4])
assert_eq(OSError.__new__(OSError, again, "a", Indexed()).characters_written, 4)
