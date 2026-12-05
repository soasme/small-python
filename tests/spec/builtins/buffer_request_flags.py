# spec: PLS-315 24.4.1
# description: GetBuffer passes the consumer's flags to __buffer__: 284 from
# the constructors, memoryview equality, %b and slice assignment, which keep
# the buffer's shape, and 0 from every consumer that reads only the bytes.
from harness import *

seen = []
class B:
    def __init__(self, data): self.data = data
    def __buffer__(self, flags):
        seen.append(flags)
        return memoryview(self.data)
    def __release_buffer__(self, view): pass

def flags(action, data=b"1+1"):
    seen.clear()
    action(B(data))
    return seen

for full in (bytes, bytearray, memoryview, lambda b: memoryview(b"1+1") == b, lambda b: b"%b" % (b,),
             lambda b: bytearray(b"abc").__setitem__(slice(0, 1), b), lambda b: memoryview(bytearray(b"abc")).__setitem__(slice(0, 3), b)):
    assert_eq(flags(full), [284])
for simple in (lambda b: compile(b, "s", "eval"), eval, lambda b: b"".join([b]), lambda b: b"x" + b, lambda b: b"x".find(b),
               lambda b: b in b"x1+1", lambda b: bytearray(b"1+1") == b, int.from_bytes, lambda b: str(b, "ascii"),
               lambda b: bytearray().extend(b), lambda b: b"x".replace(b, b"y"), lambda b: b"x".startswith(b)):
    assert_eq(flags(simple), [0])
assert_eq(flags(exec, b"pass"), [0])
assert_eq(flags(float, b"1.5"), [0])
assert_eq(flags(int, b"12"), [0])
