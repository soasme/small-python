# spec: PLS-315 27.1.5, 27.1.6, 19.3.26, 19.3.27, 19.3.34
# description: map(), filter(), next() of a map, and the key of sorted(),
# list.sort(), min() and max() call a builtin that runs Python code (a
# generator it drains or resumes, a method it looks up) once for each item,
# in order, and keep its result. Inside functions as at module level.
from harness import *

def gen():
    yield 3
    yield 1

class Shown:
    def __repr__(self): return "shown"
    def __len__(self): return 2

def results():
    g = gen()
    out = [list(map(list, [gen(), gen()])), list(map(sum, [gen()])), list(map(tuple, [gen()])),
           list(map(repr, [Shown()])), list(map(len, [Shown()])), list(map(g.send, [None])),
           next(map(type(g).__next__, [g]))]
    out.append([type(x).__name__ for x in filter(list, [gen()])])
    out.append(len(list(filter(sorted, [gen(), iter(())]))))
    out.append([list(x) for x in sorted([iter([2]), iter([1, 0])], key=sorted)])
    items = [iter([5]), iter([4, 9])]
    items.sort(key=max)
    out.append([list(x) for x in items])
    out.append(list(max([gen(), iter([7])], key=list)))
    out.append(list(min([iter([7]), gen()], key=list)))
    h = gen()
    out.append(max([h], key=type(h).__next__) is h)
    return out

expected = [[[3, 1], [3, 1]], [4], [(3, 1)], ["shown"], [2], [3], 1, ["generator"], 1,
            [[], []], [[], []], [], [], True]

def main():
    return results()

assert_eq(main(), expected)
assert_eq(results(), expected)
