# spec: PLS-315 23.4, 13.3.4
# description: The bound str.format method takes a ** mapping with keys that
# are not strings, naming only its string keys; str.format called through the
# class, like every other callable, rejects such a key.
from harness import *
class O:
    def __format__(s, spec): return "O" + spec
def check():
    assert_eq("{0}{x}".format(5, **{1: 2, "x": 3}), "53")
    assert_eq("{x:y}".format(**{1: O(), "x": O()}), "Oy")
    bound = "{x}".format
    assert_eq(bound(**{(1,): 2, "x": 4}), "4")
    try: "{1}".format(**{1: 2})
    except IndexError: pass
    else: raise AssertionError("no error")
    for call in (lambda: str.format("{x}", **{1: 2, "x": 3}), lambda: dict(**{1: 2}), lambda: (lambda **k: k)(**{1: 2})):
        try: call()
        except TypeError as e: assert_eq(str(e), "keywords must be strings")
        else: raise AssertionError("no error")
check()
def local():
    check()
local()
