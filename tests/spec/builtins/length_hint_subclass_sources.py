# spec: PLS-315 7.7.6, 7.7.7
# description: A list or tuple subclass with a Python __len__, or an
# iterable with a Python __length_hint__, has its LengthHint asked when
# list(), sorted(), a starred display, list.extend or += take its items:
# the hint's calls happen once, after the iterator, a TypeError from
# __len__ falls back to __length_hint__, and other errors propagate.
from harness import *

log = []

class L(list):
    def __init__(self, items, length=None):
        super().__init__(items)
        self.length = length
    def __len__(self):
        log.append("len")
        if isinstance(self.length, BaseException): raise self.length
        return list.__len__(self) if self.length is None else self.length
    def __length_hint__(self):
        log.append("hint")
        return 1

class T(tuple):
    def __len__(self):
        log.append("tlen")
        return 2

class Hinted:
    def __init__(self, hint): self.hint = hint
    def __iter__(self):
        log.append("iter")
        return iter([3, 1])
    def __length_hint__(self):
        log.append("hint")
        if isinstance(self.hint, BaseException): raise self.hint
        return self.hint

def attempt(f):
    del log[:]
    try: return f(), log[:]
    except Exception as e: return type(e).__name__, str(e), log[:]

def augmented(source):
    x = [0]
    x += source
    return x

def extended(source):
    x = [0]
    x.extend(source)
    return x

def main():
    out = []
    for make in (lambda: L([2, 1]), lambda: L([2, 1], TypeError("t")), lambda: L([2, 1], KeyError("k")),
                 lambda: T((2, 1)), lambda: Hinted(2), lambda: Hinted(TypeError("t")), lambda: Hinted("x"),
                 lambda: Hinted(-1), lambda: Hinted(ZeroDivisionError("z"))):
        out.append([attempt(lambda: list(make())), attempt(lambda: sorted(make())), attempt(lambda: [*make()]),
                    attempt(lambda: extended(make())), attempt(lambda: augmented(make())),
                    attempt(lambda: sorted(make(), key=lambda v: -v)), attempt(lambda: min(make()))])
    return out

# min() asks no hint; the other six do, as their items are taken.
def taken(calls):
    return calls[:1] if calls[0] == "iter" else []

def gives(items, calls):
    return [(items, calls), (sorted(items), calls), (items, calls), ([0] + items, calls), ([0] + items, calls),
            (sorted(items, reverse=True), calls), (min(items), taken(calls))]

def fails(name, message, calls):
    return [(name, message, calls)] * 6 + [(1, taken(calls))]

hinted = ["iter", "hint"]
expected = [gives([2, 1], ["len"]), gives([2, 1], ["len", "hint"]), fails("KeyError", "'k'", ["len"]), gives([2, 1], ["tlen"]),
            gives([3, 1], hinted), gives([3, 1], hinted),
            fails("TypeError", "Hinted.__length_hint__() must return an int, not str", hinted),
            fails("ValueError", "Hinted.__length_hint__() must return a non-negative int", hinted),
            fails("ZeroDivisionError", "z", hinted)]

assert_eq(main(), expected)
