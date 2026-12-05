# spec: PLS-315 26.6, 7.2.4
# description: a mappingproxy inside a list or tuple compared with an
# object whose __eq__ declines compares as it does alone: its own == runs
# first and compares a copy of the mapping with the other object, so that
# object's __eq__ sees the copy once and never the proxy, whether the proxy
# is the left or the right item.
from harness import *

seen = []
class N:
    def __eq__(self, other):
        seen.append(type(other).__name__)
        return NotImplemented

proxy = type(type.__dict__)({"a": 1})
for left, right, expected, calls in (([proxy], [N()], False, ["dict"]), ((proxy, 1), (N(), 1), False, ["dict"]),
                                     ([[proxy]], [[N()]], False, ["dict"]), ([N()], [proxy], False, ["mappingproxy", "dict"]),
                                     ([proxy], [{"a": 1}], True, [])):
    seen.clear()
    assert_eq(left == right, expected)
    assert_eq(seen, calls)
seen.clear()
assert_eq([proxy] != [N()], True)
assert_eq(seen, ["dict"])

class M(dict):
    def __eq__(self, other):
        seen.append("M:" + type(other).__name__)
        return NotImplemented
seen.clear()
assert_eq([type(proxy)(M(a=1))] == [N()], False)
assert_eq(seen, ["M:N", "M"])
