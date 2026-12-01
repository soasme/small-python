# spec: PLS-315 26, 26.3.2, 26.4
# description: A set's operator methods return NotImplemented for a dict view,
# so `s | view` and `s |= view` reach the view's operators; `|`, `-` and `^`
# with a keys view of an exact dict or frozendict on the left reuse the keys'
# stored hashes, while an items view or a dict subclass's keys hash again.
from harness import *

calls = 0

class H:
    def __init__(self, v): self.v = v
    def __hash__(self):
        global calls
        calls += 1
        return hash(self.v)
    def __eq__(self, other): return isinstance(other, H) and other.v == self.v

class D(dict):
    pass

def counted(f):
    global calls
    calls = 0
    result = f()
    return sorted(x.v if isinstance(x, H) else x[0].v for x in result), calls

def main():
    d = {1: 'a'}
    keys = d.keys()
    out = [set().__or__(keys), set().__ior__(keys), set().__and__(keys), set().__iand__(keys), set().__sub__(keys),
           set().__isub__(keys), set().__xor__(keys), set().__ixor__(keys), frozenset().__or__(keys), set().__or__([1]),
           set().__eq__(keys), frozenset().__le__(keys)]
    s = set()
    s |= keys
    out.append(s)
    out.append({2} | keys)

    h = {H(1): 1, H(2): 2}
    out.append(counted(lambda: h.keys() | set()))
    out.append(counted(lambda: h.keys() - {H(1)}))
    out.append(counted(lambda: h.keys() ^ set()))
    out.append(counted(lambda: frozendict(h).keys() | set()))
    out.append(counted(lambda: D(h).keys() | set()))
    out.append(counted(lambda: set() | h.keys()))
    out.append(counted(lambda: h.items() | set()))
    # An items view's unhashable value fails the set's making.
    for f in (lambda: {1: []}.items() | set(), lambda: {1: []}.items() - {2}, lambda: {1: []}.items() ^ set()):
        try: f()
        except TypeError as e: out.append(str(e))
    return out

NI = NotImplemented
expected = [NI, NI, NI, NI, NI, NI, NI, NI, NI, NI, NI, NI, {1}, {1, 2},
            ([1, 2], 0), ([2], 1), ([1, 2], 0), ([1, 2], 0), ([1, 2], 2), ([1, 2], 2), ([1, 2], 2)] + \
           ["cannot use 'tuple' as a set element (unhashable type: 'list')"] * 3

assert_eq(main(), expected)
