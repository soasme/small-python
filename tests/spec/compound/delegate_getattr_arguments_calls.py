# spec: PLS-315 27.2.2, 13.16.3
# description: throw() with one to three arguments into a generator
# suspended in a yield from of an iterator instance that finds throw and
# close through its Python __getattr__: a throw method it returns gets the
# arguments as given, even ones throw() would refuse; an AttributeError
# raises the exception at the yield from, or the TypeError of refused
# arguments to the caller, the next resume still reaching the delegate;
# another error goes to the caller, leaving the generator suspended. A GeneratorExit class with refused arguments closes
# the delegate through its __getattr__ first, an error looking up close
# is unraisable, then the TypeError goes to the caller.
from harness import *
log = []
class Made(Exception):
    def __init__(self, *args):
        log.append(("made", args))
        super().__init__(*args)
class Inner:
    def throw(self, *args):
        log.append(("throw", args))
        return "thrown"
    def close(self):
        log.append("close")
class Asked:
    def __init__(self, error):
        self.error = error
        self.inner = Inner()
    def __iter__(self): return self
    def __next__(self): return 1
    def __getattr__(self, name):
        log.append(name)
        if self.error: raise self.error
        return getattr(self.inner, name)
def run(error, *args):
    log.clear()
    def outer():
        try:
            yield from Asked(error)
        except Exception as e:
            log.append(("caught", type(e).__name__))
            yield "after"
    g = outer()
    next(g)
    try:
        log.append(g.throw(*args))
    except BaseException as e:
        log.append(type(e).__name__)
    log.append(g.gi_suspended)
    return list(log)

def check():
    reported = []
    host.set_unraisable_hook(lambda error: reported.append(type(error).__name__))
    k = KeyError("k")
    assert_eq(run(None, Made, 3), ["throw", ("throw", (Made, 3)), "thrown", True])
    assert_eq(run(None, k, 1), ["throw", ("throw", (k, 1)), "thrown", True])
    assert_eq(run(None, KeyError, None, 2), ["throw", ("throw", (KeyError, None, 2)), "thrown", True])
    assert_eq(run(None, Made, (1, 2), None), ["throw", ("throw", (Made, (1, 2), None)), "thrown", True])
    assert_eq(run(None, GeneratorExit, 1, 2), ["close", "close", "TypeError", True])
    assert_eq(run(None, 1), ["throw", ("throw", (1,)), "thrown", True])
    absent = AttributeError("absent")
    assert_eq(run(absent, Made, 3), ["throw", ("made", (3,)), ("caught", "Made"), "after", True])
    assert_eq(run(absent, k, 1), ["throw", "TypeError", True])
    assert_eq(run(absent, KeyError, None, 2), ["throw", "TypeError", True])
    assert_eq(run(absent, Made, (1, 2), None), ["throw", ("made", (1, 2)), ("caught", "Made"), "after", True])
    assert_eq(run(absent, GeneratorExit, 1, 2), ["close", "TypeError", True])
    def resumed(*args):
        def outer():
            yield from Asked(absent)
        g = outer()
        next(g)
        assert_raises(TypeError, g.throw, *args)
        return next(g)
    assert_eq([resumed(k, 1), resumed(KeyError, None, 2), resumed(1)], [1, 1, 1])
    assert_eq(reported, [])
    broken = ZeroDivisionError("broken")
    for args in ((Made, 3), (k, 1), (KeyError, None, 2)):
        assert_eq(run(broken, *args), ["throw", "ZeroDivisionError", True])
    assert_eq(run(broken, GeneratorExit, 1, 2), ["close", "TypeError", True])
    assert_eq(reported, ["ZeroDivisionError"])

check()
def nested():
    check()
nested()
