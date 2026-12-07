# spec: PLS-315 27.2.2, 13.16.3
# description: throw(cls, value) into a generator suspended in a yield from
# of an iterator instance: a Python throw method gets the arguments as
# given and its result is the throw's; without throw, cls(value) is made
# by its Python __init__ and raised at the yield from; a GeneratorExit
# subclass closes the delegate by its Python close first, then is made
# with the value, by a Python __init__ or natively, and raised.
from harness import *
log = []
class Made(Exception):
    def __init__(self, *args):
        log.append(("made", args))
        super().__init__(*args)
class Exit(GeneratorExit):
    def __init__(self, *args):
        log.append(("exit", args))
        super().__init__(*args)
class NativeExit(GeneratorExit):
    pass
class Bare:
    def __iter__(self): return self
    def __next__(self): return 1
class Throws(Bare):
    def throw(self, *args):
        log.append(("throw", args))
        return "thrown"
    def close(self):
        log.append("close")
def run(delegate, *args):
    log.clear()
    def outer():
        try:
            yield from delegate
        except Exception as e:
            log.append(("caught", type(e).__name__, e.args))
            yield "after"
    g = outer()
    next(g)
    try:
        log.append(g.throw(*args))
    except BaseException as e:
        log.append((type(e).__name__, e.args))
    return list(log)

def check():
    assert_eq(run(Throws(), Made, 3), [("throw", (Made, 3)), "thrown"])
    assert_eq(run(Throws(), KeyError, (1, 2), None), [("throw", (KeyError, (1, 2), None)), "thrown"])
    assert_eq(run(Bare(), Made, 3), [("made", (3,)), ("caught", "Made", (3,)), "after"])
    assert_eq(run(Bare(), Made, (1, 2)), [("made", (1, 2)), ("caught", "Made", (1, 2)), "after"])
    assert_eq(run(Throws(), Exit, (4, 5)), ["close", ("exit", (4, 5)), ("Exit", (4, 5))])
    assert_eq(run(Throws(), NativeExit, (4, 5)), ["close", ("NativeExit", (4, 5))])
    assert_eq(run(Bare(), Exit, 6), [("exit", (6,)), ("Exit", (6,))])

check()
def nested():
    check()
nested()
