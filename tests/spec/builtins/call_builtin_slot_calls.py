# spec: PLS-315 7.4.1, 7.3.2, 19.3.26, 19.3.34
# description: calling an instance whose class's __call__ is a builtin
# function calls that builtin with the arguments and keywords as given, no
# self: sorted with a Python key, max of nine items compared by their
# Python __gt__, and max with a key, inside comprehensions too.
from harness import *
log = []
class Item:
    def __init__(self, v): self.v = v
    def __gt__(self, other):
        log.append((self.v, other.v))
        return self.v > other.v
class Sorter:
    __call__ = sorted
class Maxer:
    __call__ = max

def check():
    log.clear()
    assert_eq(Sorter()([3, 1, 2], key=lambda x: -x), [3, 2, 1])
    items = [Item(v) for v in (4, 9, 2, 7, 1, 8, 3, 6, 5)]
    assert_eq(Maxer()(*items), items[1])
    assert_eq(log, [(9, 4), (2, 9), (7, 9), (1, 9), (8, 9), (3, 9), (6, 9), (5, 9)])
    assert_eq(Maxer()(items[0], items[1], key=lambda i: -i.v), items[0])
    assert_eq([Sorter()([2, 1], reverse=r) for r in (True, False)], [[2, 1], [1, 2]])

check()
def nested():
    check()
nested()
