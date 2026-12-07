# spec: PLS-315 27.1.7, 19.3.27, 27.1.2
# description: an iterator of reversed or of iter() over a sequence with a
# Python __len__ and __getitem__ calls __getitem__ for each item it gives,
# through next(), its __next__ method bound or through the type, and a for
# loop; an instance of a subclass of reversed does the same, also with a
# default to next().
from harness import *
log = []
class R(reversed): pass
class S:
    def __len__(self): return 2
    def __getitem__(self, i):
        log.append(i)
        if i > 1: raise IndexError
        return i * 10

def check():
    log.clear()
    r = R(S())
    assert_eq((next(r), r.__next__(), next(r, "end")), (10, 0, "end"))
    assert_eq([x for x in R(S())], [10, 0])
    p = reversed(S())
    assert_eq((p.__next__(), type(p).__next__(p)), (10, 0))
    i = iter(S())
    assert_eq((i.__next__(), next(i), next(i, "end")), (0, 10, "end"))
    assert_eq(log, [1, 0, 1, 0, 1, 0, 0, 1, 2])

check()
def nested():
    check()
nested()
