# spec: PLS-315 28.6, 26.4
# description: Cells compare by their contents, so cells holding a dict's
# keys or items view and a set order as the view and the set do: by size,
# then by containment, in every direction.
from harness import *

def cell_of(v):
    return (lambda: v).__closure__[0]

def main():
    k, s, t = {1: 2, 3: 4}.keys(), {1, 3}, {1, 3, 5}
    return [cell_of(k) < cell_of(t), cell_of(k) <= cell_of(s), cell_of(k) >= cell_of(s), cell_of(k) >= cell_of(t),
            cell_of(k) < cell_of(s), cell_of(k) <= cell_of({1}), cell_of(k) > cell_of({1}), cell_of(k) == cell_of(s),
            cell_of({1: 0}.items()) <= cell_of({(1, 0)}), cell_of(s) < cell_of(k)]

assert_eq(main(), [True, True, True, False, False, False, True, True, True, False])
