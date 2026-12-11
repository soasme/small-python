# spec: PLS-315 19.3.31, 7.5.1
# description: print converts flush to a bool first, before checking sep and end and before writing, calling its Python __bool__ or __len__ in the running program; a non-bool __bool__ result and an exception from it propagate.
from harness import *

log = []
class Truth:
    def __init__(self, value):
        self.value = value
    def __bool__(self):
        log.append("bool")
        if isinstance(self.value, type):
            raise self.value("raised")
        return self.value
class Sized:
    def __len__(self):
        log.append("len")
        return 0
class File:
    def write(self, text):
        log.append(text)
    def flush(self):
        log.append("flush")
class Shown:
    def __str__(self):
        return "shown"

out = File()
print("a", file=out, flush=Truth(True))
assert_eq(log, ["bool", "a", "\n", "flush"])
log.clear()
print("b", file=out, flush=Sized())
assert_eq(log, ["len", "b", "\n"])
log.clear()
print(Shown(), Shown(), sep="-", end="", file=out, flush=Truth(False))
print(*[1, 2], **{"file": out, "flush": Truth(True), "sep": "+"})
assert_eq(log, ["bool", "shown", "-", "shown", "", "bool", "1", "+", "2", "\n", "flush"])
log.clear()
assert_raises(TypeError, lambda: print("c", sep=1, file=out, flush=Truth(True)))
assert_eq(log, ["bool"])
log.clear()
assert_raises(KeyError, lambda: print("d", file=out, flush=Truth(KeyError)))
assert_raises(TypeError, lambda: print("e", file=out, flush=Truth(2)))
assert_raises(TypeError, lambda: print("f", bogus=1, flush=Truth(True)))
assert_eq(log, ["bool", "bool"])
def inside():
    print("g", file=out, flush=Truth(True))
log.clear()
inside()
assert_eq(log, ["bool", "g", "\n", "flush"])
