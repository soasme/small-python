# spec: PLS-315 26.3, 26.1, 7.2.5
# description: Set and frozenset comparisons and operators, dictionary
# equality and dict.update compare equal-hash elements with RichCompareBool,
# so an __eq__ that is a property, a descriptor's Python __get__, a
# staticmethod, a classmethod or a callable instance is called with the
# arguments its binding gives, including inside tuple keys.
from harness import *
log = []
class Dsc:
    def __init__(s, f): s.f = f
    def __get__(s, o, t): return s.f.__get__(o, t)
class Eq:
    def __call__(s, o): log.append("instance"); return True
class V:
    def __init__(s, v): s.v = v
    def __hash__(s): return hash(s.v)
FORMS = {"property": property(lambda s: lambda o: log.append("property") or s.v == o.v),
         "descriptor": Dsc(lambda s, o: log.append("descriptor") or s.v == o.v),
         "static": staticmethod(lambda o: log.append("static") or True),
         "class": classmethod(lambda cls, o: log.append("class") or True), "instance": Eq()}
def results(K):
    out = [{K(1)} == {K(1)}, {K(1)} != {K(1)}, {K(1)} <= {K(1)}, {K(1)} < {K(1), K(2)}, frozenset([K(1)]) == frozenset([K(1)]),
           len({K(1)} - {K(1)}), len({K(1)} & {K(1)}), len({K(1)} | {K(1)}), len({K(1)} ^ {K(1)}), {K(1)}.isdisjoint({K(1)}),
           {K(1): 1} == {K(1): 1}, {(K(1), 2)} == {(K(1), 2)}]
    s = {K(1)}; s -= {K(1)}; t = {K(1)}; t |= {K(1)}
    d = {K(1): 1}; d.update({K(1): 3})
    return out + [len(s), len(t), list(d.values())]
expected = [True, False, True, True, True, 0, 1, 1, 0, False, True, True, 0, 1, [3]]
def check():
    for name, form in FORMS.items():
        K = type(name, (V,), {"__eq__": form, "__hash__": V.__hash__})
        del log[:]
        assert_eq(results(K), expected, name)
        assert_eq(set(log), {name}, name)
check()
def local():
    check()
local()
