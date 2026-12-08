# spec: PLS-315 7.5.1, 7.5.3, 7.3.2, 10.3, 15.5.1
# description: ToBoolean of what a comparison, __contains__, __exit__ or
# __instancecheck__ returns, and ToIndex of what __len__ returns, call the
# result's __bool__ or __index__ through LookupSpecial, so a descriptor's
# Python __get__, a property, a staticmethod or a classmethod gives the
# callable, read once per test; a read error propagates; enumerate's start,
# round's ndigits, sort's reverse, memoryview stores, compile's arguments,
# and any, all and filter testing a __len__ result convert the same way.
from harness import *
L = []
class G:
    def __init__(s, r): s.r = r
    def __get__(s, o, t): L.append(("get", t.__name__)); return lambda: s.r
FORMS = [G(True), property(lambda s: (L.append("prop"), lambda: True)[1]), staticmethod(lambda: (L.append("stat"), True)[1]),
         classmethod(lambda c: (L.append(c.__name__), True)[1])]
def make(form, name="__bool__"):
    return type("R", (), {name: form})
def results(R):
    class X:
        def __eq__(s, o): return R()
        def __lt__(s, o): return R()
        def __contains__(s, o): return R()
        def __enter__(s): return s
        def __exit__(s, *a): return R()
    class M(type):
        def __instancecheck__(s, o): return R()
    class Z(metaclass=M): pass
    x = X()
    out = [[1, x].index(x), x in [1], 1 in x, 1 not in x, isinstance(1, Z), [x].count(x), sorted([X(), X()]) == [], min([X(), X()]) is not None]
    with x:
        raise KeyError
    out.append(not R())
    view = memoryview(bytearray(1)).cast("?")
    view[0] = R()
    out += [view[0], compile("1", "f", "eval", 0, R()).co_filename]
    return out, list(L)
def check():
    for form in FORMS:
        L.clear()
        out, taken = results(make(form))
        assert_eq(out, [0, True, True, False, True, 1, False, True, False, True, "f"])
        assert_eq(len(taken), 11)
    bad = make(property(lambda s: 1 / 0))
    try: results(bad)
    except ZeroDivisionError: pass
    else: raise AssertionError("no error")
    for form in (G(2), property(lambda s: lambda: 2), staticmethod(lambda: 2), classmethod(lambda c: 2)):
        L.clear()
        R = make(form, "__index__")
        class Y:
            def __len__(s): return R()
        class W:
            def __len__(s): return R()
            def __getitem__(s, i): return i
        assert_eq((len(Y()), bool(Y()), not Y(), list(reversed(W())), list(enumerate("ab", R())), round(1.25, R()),
                   round(1.25, ndigits=R()), sorted([1, 2], reverse=Y())), (2, True, False, [1, 0], [(2, "a"), (3, "b")], 1.25, 1.25, [2, 1]))
        view = memoryview(bytearray(1))
        view[0] = R()
        assert_eq((any([Y()]), all([Y(), Y()]), len(list(filter(None, [Y(), Y()]))), view[0],
                   compile("1", "f", "eval", optimize=R()).co_filename), (True, True, 2, 2, "f"))
check()
def local():
    check()
local()
