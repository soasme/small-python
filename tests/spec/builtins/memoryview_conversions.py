# spec: PLS-315 24.4
# description: An item written to a memoryview converts the index before the value, maps the conversion's TypeError, ValueError and OverflowError to the format's errors except under '?', refuses read-only views and deletion before converting the index, and calls __index__, __float__, __complex__, __bool__ and __len__ in the running program.
from harness import *

log = []
class Index:
    def __init__(self, n):
        self.n = n
    def __index__(self):
        log.append(("index", self.n))
        if isinstance(self.n, type):
            raise self.n("raised")
        return self.n
class Real:
    def __float__(self):
        log.append("float")
        return 2.5
class Pair:
    def __complex__(self):
        log.append("complex")
        return 1 + 2j
class Truth:
    def __init__(self, value):
        self.value = value
    def __bool__(self):
        log.append("bool")
        return self.value
class Sized:
    def __len__(self):
        log.append("len")
        return 0

data = memoryview(bytearray(4))
data[Index(1)] = Index(66)
data.__setitem__(Index(2), Index(67))
assert_eq([bytes(data), log], [b"\x00BC\x00", [("index", 1), ("index", 66), ("index", 2), ("index", 67)]])
log.clear()
assert_raises(IndexError, lambda: data.__setitem__(Index(9), Index(1)))
assert_eq(log, [("index", 9)])
log.clear()
assert_raises(TypeError, lambda: memoryview(b"ab").__setitem__(Index(0), 1))
assert_raises(TypeError, lambda: data.__delitem__(Index(0)))
assert_eq(log, [])

def message(f):
    try:
        f()
    except Exception as e:
        return type(e).__name__, str(e)
assert_eq([message(lambda: data.__setitem__(0, Index(error))) for error in (TypeError, ValueError, OverflowError, KeyError)],
          [("TypeError", "memoryview: invalid type for format 'B'"), ("ValueError", "memoryview: invalid value for format 'B'"),
           ("ValueError", "memoryview: invalid value for format 'B'"), ("KeyError", "'raised'")])
assert_eq(message(lambda: data.__setitem__(0, Index(300))), ("ValueError", "memoryview: invalid value for format 'B'"))
assert_eq(message(lambda: data.__setitem__(0, Index("x"))), ("TypeError", "memoryview: invalid type for format 'B'"))

real = memoryview(bytearray(16)).cast("d")
real.__setitem__(Index(0), Real())
real[1] = Index(3)
assert_eq([real[0], real[1]], [2.5, 3.0])
assert_eq(message(lambda: real.__setitem__(0, Index(ValueError))), ("ValueError", "memoryview: invalid value for format 'd'"))
pair = memoryview(bytearray(16)).cast("Zd")
pair.__setitem__(Index(0), Pair())
assert_eq(pair[0], 1 + 2j)
flags = memoryview(bytearray(2)).cast("?")
flags.__setitem__(Index(0), Truth(True))
flags[1] = Sized()
assert_eq([flags[0], flags[1]], [True, False])
assert_eq(message(lambda: flags.__setitem__(0, Truth(2))), ("TypeError", "Truth.__bool__() must return a bool, not int"))

class Releases:
    def __init__(self, view):
        self.view = view
    def __index__(self):
        self.view.release()
        return 1
held = memoryview(bytearray(2))
assert_eq(message(lambda: held.__setitem__(0, Releases(held))), ("ValueError", "operation forbidden on released memoryview object"))
array = bytearray(2)
array[Index(1)] = Index(7)
assert_eq(array, bytearray(b"\x00\x07"))
