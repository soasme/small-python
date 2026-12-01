# spec: PLS-315 23.7, 25.4.1, 26.4
# description: The repr and str of a dict view, a slice and an
# Interpolation call their parts' Python __repr__ in order, inside str(),
# repr(), ascii(), format() and f-strings; a view lists its items before
# any is shown, so a __repr__ that changes the dict does not change what
# shows, a view inside itself shows itself once more, then an ellipsis,
# and a __repr__'s exception propagates.
from harness import *

log = []

class P:
    def __init__(self, v, effect=None): self.v, self.effect = v, effect
    def __repr__(self):
        for _ in range(2): pass
        log.append(self.v)
        if self.effect: self.effect()
        return f"P{self.v}"

def shown(f):
    del log[:]
    try: return f(), log[:]
    except Exception as e: return type(e).__name__, str(e), log[:]

def raising():
    raise KeyError("r")

def main():
    d = {P(1): P(2), P(3): P(4)}
    changing = {}
    changing[P(5, changing.clear)] = 1
    changing[P(6)] = 2
    nested = {}
    nested[0] = nested.values()
    interpolation = t"{P(7)!r:>3}".interpolations[0]
    return [shown(lambda: repr(d.keys())), shown(lambda: str(d.values())), shown(lambda: repr(d.items())),
            shown(lambda: ascii(frozendict(d).keys())), shown(lambda: f"{d.values()}"), shown(lambda: format(d.keys(), "")),
            shown(lambda: repr(changing.keys())), shown(lambda: repr(nested.values())),
            shown(lambda: repr({P(8, raising): 1}.keys())),
            shown(lambda: repr(slice(P(9), [P(10)]))), shown(lambda: str(slice(None, P(11), P(12)))),
            shown(lambda: f"{slice(P(13), 2)!r:>21}"), shown(lambda: repr(slice(P(14, raising), 1))),
            shown(lambda: repr(interpolation)), shown(lambda: repr([d.keys(), slice(P(15), 0)])), shown(lambda: repr({}.items()))]

expected = [("dict_keys([P1, P3])", [1, 3]), ("dict_values([P2, P4])", [2, 4]), ("dict_items([(P1, P2), (P3, P4)])", [1, 2, 3, 4]),
            ("dict_keys([P1, P3])", [1, 3]),
            ("dict_values([P2, P4])", [2, 4]), ("dict_keys([P1, P3])", [1, 3]),
            ("dict_keys([P5, P6])", [5, 6]), ("dict_values([dict_values([...])])", []), ("KeyError", "'r'", [8]),
            ("slice(P9, [P10], None)", [9, 10]), ("slice(None, P11, P12)", [11, 12]), ("  slice(P13, 2, None)", [13]),
            ("KeyError", "'r'", [14]), ("Interpolation(P7, 'P(7)', 'r', '>3')", [7]),
            ("[dict_keys([P1, P3]), slice(P15, 0, None)]", [1, 3, 15]), ("dict_items([])", [])]

assert_eq(main(), expected)
