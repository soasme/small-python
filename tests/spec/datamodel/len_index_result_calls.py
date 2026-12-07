# spec: PLS-315 7.5.1, 7.5.2, 7.7.7
# description: a __len__ answering an object with a Python __index__ has
# that __index__ called, once, wherever the length is taken: truth testing
# in all() and any() over a list or a generator, filter(None, ...), map(bool,
# ...), sorted()'s reverse, bool as a sorted() or min() key, len(), and
# the length hint list() asks of a sequence iterator; a negative index
# raises ValueError, a non-int one TypeError naming the __index__.
from harness import *
log = []
class Index:
    def __init__(self, v): self.v = v
    def __index__(self):
        log.append(self.v)
        return self.v
class Wrong:
    def __index__(self): return "x"
def sized(result):
    class Sized:
        def __len__(self): return result
    return Sized()
class Seq:
    def __len__(self): return Index(2)
    def __getitem__(self, i): return i

def outcome(result):
    out = []
    for f in (lambda: all([sized(result)]), lambda: any(x for x in [sized(result)]), lambda: list(filter(None, [sized(result)])) != [],
              lambda: list(map(bool, [sized(result)])), lambda: sorted([2, 1], reverse=sized(result)),
              lambda: len(sorted([1, sized(result)], key=bool)), lambda: min([sized(result)], key=bool) is not None, lambda: len(sized(result))):
        try:
            out.append(f())
        except (ValueError, TypeError) as e:
            out.append((type(e).__name__, str(e)))
    return out

def check():
    log.clear()
    assert_eq(outcome(Index(0)), [False, False, False, [False], [1, 2], 2, True, 0])
    assert_eq(outcome(Index(3)), [True, True, True, [True], [2, 1], 2, True, 3])
    assert_eq(log, [0] * 8 + [3] * 8)
    negative = ("ValueError", "__len__() should return >= 0")
    assert_eq(outcome(Index(-1)), [negative] * 8)
    assert_eq(outcome(Wrong()), [("TypeError", "Wrong.__index__() must return an int, not str")] * 8)
    log.clear()
    assert_eq(list(reversed(Seq())), [1, 0])
    assert_eq(log, [2, 2])

check()
def nested():
    check()
nested()
