# spec: PLS-315 26.4, 26.1
# description: Membership of a tuple in a dict's keys or items view hashes
# the tuple's items in order by their Python __hash__ methods, then
# compares by __eq__; an unhashable item after them and a raising
# __hash__ propagate their exceptions.
from harness import *

log = []

class H:
    def __init__(self, v, fail=False): self.v, self.fail = v, fail
    def __hash__(self):
        for _ in range(2): pass
        log.append(("h", self.v))
        if self.fail: raise KeyError("h")
        return hash(self.v)
    def __eq__(self, other):
        log.append(("e", self.v))
        return isinstance(other, H) and other.v == self.v

def shown(f):
    del log[:]
    try: return f(), log[:]
    except Exception as e: return type(e).__name__, str(e), log[:]

def main():
    a = H(1)
    keyed = {(a, 1): 0}
    d = {a: (a, 2)}
    return [shown(lambda: (H(1), 1) in keyed.keys()), shown(lambda: (H(1), 2) in keyed.keys()),
            shown(lambda: (H(1), (H(1), 2)) in d.items()), shown(lambda: ((H(3), H(4)), 1) in keyed.keys()),
            shown(lambda: (H(1), []) in keyed.keys()), shown(lambda: (H(5, True), 1) in keyed.keys()),
            shown(lambda: (H(1), 1) not in keyed.keys()), shown(lambda: ((H(1), 1), 0) in keyed.items()),
            shown(lambda: ((H(5, True), 1), 0) in keyed.items())]

expected = [(True, [('h', 1), ('e', 1)]),
            (False, [('h', 1)]),
            (True, [('h', 1), ('e', 1), ('e', 1)]),
            (False, [('h', 3), ('h', 4)]),
            ('TypeError', "cannot use 'tuple' as a dict key (unhashable type: 'list')", [('h', 1)]),
            ('KeyError', "'h'", [('h', 5)]),
            (False, [('h', 1), ('e', 1)]),
            (True, [('h', 1), ('e', 1)]),
            ('KeyError', "'h'", [('h', 5)])]

assert_eq(main(), expected)
