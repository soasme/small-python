# spec: PLS-315 27.1.5
# description: filter() of a native function that is neither a builtin
# function nor a class, a method descriptor or a builtin's bound method,
# calls it on each item and keeps those whose result is true. In a list,
# a for loop and next(), inside functions as at module level.
from harness import *

def kept():
    out = [list(filter(str.isdigit, ["1", "a", "22"])), list(filter([1, 2, 1].count, [1, 3, 2]))]
    for x in filter({1: 0, 2: 3}.get, [1, 2, 4]): out.append(x)
    it = filter("ab".__contains__, "xay")
    out += [next(it), next(it, "end")]
    return out

expected = [["1", "22"], [1, 2], 2, "a", "end"]

def main():
    return kept()

assert_eq(main(), expected)
assert_eq(kept(), expected)
