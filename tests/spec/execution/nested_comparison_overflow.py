# spec: PLS-315 9.6
# description: comparing containers or dictionary views that contain one
# another without end raises RecursionError whose message ends with " in
# comparison", whichever nested operation (iteration, a key's hash, a
# value's equality) reaches the limit; the program then continues.
from harness import *

def overflow(left, right):
    e = assert_raises(RecursionError, lambda: left == right)
    assert_true(str(e).startswith("Stack overflow (used ") and str(e).endswith(" in comparison"), str(e))

a = []; b = []
a.append(b); b.append(a)
overflow(a, b)

a = {}; b = {}
a[1] = b.items(); b[1] = a.items()
overflow(a.items(), b.items())

a = {}; b = {}
a[(1, 2)] = b.items(); b[(1, 2)] = a.items()
overflow(a.items(), b.items())

assert_eq({1: [1]}.items() == {1: [1]}.items(), True)
