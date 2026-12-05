# spec: PLS-315 25.3.2, 25.4.1
# description: range and slice __reduce__ take no arguments and return the
# type with the (start, stop, step) triple, which rebuilds an equal object;
# slice parts of any type are kept as given. A missing receiver, a receiver
# of another type and an extra argument are TypeErrors.
from harness import *

for kind, value, triple in ((range, range(1, 9, 2), (1, 9, 2)), (range, range(4), (0, 4, 1)),
                            (slice, slice(1, 2, 3), (1, 2, 3)), (slice, slice(None), (None, None, None)),
                            (slice, slice("a", [1]), ("a", [1], None))):
    assert_eq(value.__reduce__(), (kind, triple))
    assert_eq(value.__reduce_ex__(2), (kind, triple))
    rebuild, arguments = value.__reduce__()
    assert_eq(rebuild(*arguments), value)
    name = kind.__name__
    assert_eq(kind.__reduce__.__qualname__, name + ".__reduce__")
    e = assert_raises(TypeError, kind.__reduce__)
    assert_eq(str(e), f"unbound method {name}.__reduce__() needs an argument")
    e = assert_raises(TypeError, kind.__reduce__, 1)
    assert_eq(str(e), f"descriptor '__reduce__' for '{name}' objects doesn't apply to a 'int' object")
    e = assert_raises(TypeError, kind.__reduce__, value, 2)
    assert_eq(str(e), f"{name}.__reduce__() takes no arguments (1 given)")
