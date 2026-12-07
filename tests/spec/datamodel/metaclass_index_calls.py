# spec: PLS-315 7.5.3, 7.3.2, 24.1.1, 25.3
# description: a class whose metaclass defines a Python __index__ is an index
# wherever ToIndex applies: subscripts and slices of sequences, sequence
# repetition, range bounds, index arguments of builtin methods, int's base
# and bytes() and bytearray() of a size, each calling __index__ once per use.
from harness import *
log = []
class M(type):
    def __index__(cls):
        log.append(cls.__name__)
        return 3
class C(metaclass=M): pass
class B(M):
    def __bytes__(cls):
        return b"x"
class D(metaclass=B): pass

def check():
    log.clear()
    assert_eq(range(10)[C], 3)
    assert_eq([1, 2, 3, 4][C], 4)
    assert_eq("abcd"[C], "d")
    assert_eq(b"abcd"[C], 100)
    assert_eq(list(range(9))[C:], [3, 4, 5, 6, 7, 8])
    assert_eq([0] * C, [0, 0, 0])
    assert_eq("ab" * C, "ababab")
    assert_eq(range(C), range(0, 3))
    assert_eq(range(1, 9, C), range(1, 9, 3))
    assert_eq([1, 2, 3, 4].pop(C), 4)
    assert_eq("abcabc".find("a", C), 3)
    assert_eq(int("10", C), 3)
    assert_eq("ab".center(C), " ab")
    assert_eq(list(enumerate("ab", C)), [(3, "a"), (4, "b")])
    assert_eq(bytes(C), b"\0\0\0")
    assert_eq(bytearray(C), bytearray(3))
    assert_eq(log, ["C"] * 16)
    assert_eq(bytes(D), b"x")

check()
def nested():
    check()
nested()
