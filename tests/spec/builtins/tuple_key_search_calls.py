# spec: PLS-315 26.1, 26.4
# description: A dict search compares a stored tuple key that holds an item
# with a Python __eq__ as == does, item by item; dict.fromkeys and a
# keys view find an equal tuple that way, and an __eq__'s exception
# propagates.
from harness import *

log = []

class E:
    def __init__(self, v, fail=False): self.v, self.fail = v, fail
    def __hash__(self): return hash(self.v)
    def __eq__(self, other):
        for _ in range(2): pass
        log.append(self.v)
        if self.fail: raise KeyError("e")
        return isinstance(other, E) and other.v == self.v

def shown(f):
    del log[:]
    try: return f(), log[:]
    except Exception as e: return type(e).__name__, str(e), log[:]

def main():
    return [shown(lambda: list(dict.fromkeys([(E(1), 1), (E(1), 1), (E(2), 1)]).values())),
            shown(lambda: len(dict.fromkeys([(E(1), (E(3),)), (E(1), (E(3),))]))),
            shown(lambda: (E(1), 1) in {(E(1), 1): 0}.keys()),
            shown(lambda: (E(1), 2) in {(E(1), 1): 0}.items()),
            shown(lambda: dict.fromkeys([(E(4, True), 1), (E(4), 1)]))]

assert_eq(main(), [([None, None], [1]),
                   (1, [1, 3]),
                   (True, [1]),
                   (False, []),
                   ('KeyError', "'e'", [4])])
