# spec: PLS-315 24.4.2, 27.1.1
# description: iter of a one-dimensional memoryview is a memory_iterator
# that reads the view at each step: items are converted by the format, an
# item written meanwhile is seen, and a view released meanwhile raises
# ValueError at the next step. The type has no __length_hint__, cannot be
# instantiated or pickled, and a multi-dimensional view cannot be iterated.
from harness import *

view = memoryview(b"abc")
it = iter(view)
assert_eq((type(it).__name__, type(it).__module__), ("memory_iterator", "builtins"))
assert_is(iter(it), it)
assert_eq((next(it), list(it)), (97, [98, 99]))
assert_false(hasattr(it, "__length_hint__"))
assert_eq(list(memoryview(b"\x01\x00\x02\x00").cast("h")), [1, 2])
assert_eq(tuple(memoryview(b"")), ())

data = bytearray(b"ab")
view = memoryview(data)
it = iter(view)
next(it)
view[1] = 122
assert_eq(next(it), 122)

view = memoryview(b"ab")
it = iter(view)
view.release()
e = assert_raises(ValueError, next, it)
assert_eq(str(e), "operation forbidden on released memoryview object")

kind = type(iter(memoryview(b"a")))
assert_eq(str(assert_raises(TypeError, kind)), "cannot create 'memory_iterator' instances")
it = iter(memoryview(b"a"))
for call in (it.__reduce__, lambda: it.__reduce_ex__(2)):
    assert_eq(str(assert_raises(TypeError, call)), "cannot pickle 'memory_iterator' object")
e = assert_raises(NotImplementedError, iter, memoryview(b"abcd").cast("B", (2, 2)))
assert_eq(str(e), "multi-dimensional sub-views are not implemented")
