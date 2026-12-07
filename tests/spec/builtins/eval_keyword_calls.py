# spec: PLS-315 19.3.14, 19.3.15
# description: eval() and exec() with globals, locals or closure given by
# keyword run the source or code like the positional form, calling Python
# functions it reaches; an exception it raises propagates, and source is
# positional-only.
from harness import *
log = []
def note(x):
    log.append(x)
    return x

def check():
    log.clear()
    assert_eq(eval("y", locals={"y": 7}), 7)
    assert_eq(eval("note(1)", globals={"note": note}), 1)
    assert_eq(eval("z", {}, locals={"z": 4}), 4)
    g = {"note": note}
    assert_eq(exec("r = note(2)", globals=g), None)
    assert_eq(g["r"], 2)
    assert_eq(eval(compile("note(3)", "s", "eval"), globals={"note": note}), 3)
    assert_raises(ZeroDivisionError, lambda: eval("1/0", locals={}))
    assert_raises(SyntaxError, lambda: eval("(", locals={}))
    assert_raises(TypeError, lambda: eval(source="1"))
    def outer():
        v = "cell"
        def inner(): return note(v)
        return inner
    h = outer()
    assert_eq(exec(h.__code__, {"note": note}, closure=h.__closure__), None)
    assert_eq(log, [1, 2, 3, "cell"])

check()
def nested():
    check()
nested()
