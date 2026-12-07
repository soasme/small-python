# spec: PLS-315 22.1.5
# description: int.from_bytes of an instance whose class defines a Python
# __iter__ (a generator function too) or __getitem__ takes its items as
# integers in order; a TypeError from __iter__ or a non-iterator result
# becomes "cannot convert"; another error from __iter__, and any error
# while iterating, propagates; an item outside range(0, 256) raises
# ValueError; __index__ of the object is not used; on an int subclass and
# through map().
from harness import *
log = []
class Gen:
    def __iter__(self):
        log.append("iter")
        yield 1
        yield 2
class Seq:
    def __getitem__(self, i):
        log.append(i)
        if i > 1: raise IndexError
        return i + 1
class Raises:
    def __iter__(self): raise ValueError("raises")
class Refuses:
    def __iter__(self): raise TypeError("refuses")
class NonIterator:
    def __iter__(self): return 5
class Midway:
    def __iter__(self):
        yield 1
        raise TypeError("midway")
class Big:
    def __iter__(self): return iter([300])
class Indexed:
    def __index__(self): return 3
    def __iter__(self): return iter([7])
class MyInt(int): pass

def check():
    log.clear()
    assert_eq(int.from_bytes(Gen(), "big"), 258)
    assert_eq(int.from_bytes(Seq(), "little"), 513)
    assert_eq(int.from_bytes(Indexed()), 7)
    assert_eq(log, ["iter", 0, 1, 2])
    r = MyInt.from_bytes(Gen(), "big", signed=True)
    assert_eq((type(r), r), (MyInt, 258))
    assert_eq(list(map(int.from_bytes, [Gen()])), [258])
    assert_raises(ValueError, int.from_bytes, Raises())
    for o in (Refuses(), NonIterator()):
        try:
            int.from_bytes(o)
            fail("no error")
        except TypeError as e:
            assert_eq(str(e), "cannot convert '%s' object to bytes" % type(o).__name__)
    try:
        int.from_bytes(Midway())
        fail("no error")
    except TypeError as e:
        assert_eq(str(e), "midway")
    assert_raises(ValueError, int.from_bytes, Big())

check()
def nested():
    check()
nested()
