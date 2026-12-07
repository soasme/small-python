# spec: PLS-315 27.2.2
# description: throw(cls, ...) into a generator or coroutine not yet started,
# or a generator finished, makes the exception by cls's Python __init__ or __new__
# with the value as given and raises it to the caller without running the
# body, with no __context__ even inside a handler; an unstarted one is then
# closed (a generator then stops, a coroutine refuses reuse); an error making it is raised instead; a traceback argument is set
# on the exception. A finished coroutine refuses reuse instead, before
# checking or making the exception; a finished generator checks the
# arguments.
from harness import *
log = []
class Made(ValueError):
    def __init__(self, *args):
        log.append(("init", args))
        super().__init__(*args)
class New(ValueError):
    def __new__(cls, *args):
        log.append(("new", args))
        return super().__new__(cls, *args)
class Fails(ValueError):
    def __init__(self, *args):
        raise KeyError("init")
def body():
    log.append("body")
    yield 1
async def coroutine():
    log.append("body")
def finished():
    g = body()
    list(g)
    return g
try:
    raise LookupError
except LookupError as error:
    tb = error.__traceback__

def thrown(g, *args):
    try:
        g.throw(*args)
    except BaseException as e:
        return type(e).__name__, e.args, e.__context__
    fail("throw returned")

def check():
    for make, after in ((body, StopIteration), (coroutine, RuntimeError)):
        log.clear()
        g = make()
        assert_eq(thrown(g, Made, 5), ("Made", (5,), None))
        assert_raises(after, g.send, None)
        assert_eq(thrown(make(), Made, (1, 2)), ("Made", (1, 2), None))
        assert_eq(log, [("init", (5,)), ("init", (1, 2))])
    g = finished()
    log.clear()
    assert_eq(thrown(g, New, 3), ("New", (3,), None))
    assert_eq(log, [("new", (3,))])
    assert_eq(thrown(body(), Fails), ("KeyError", ("init",), None))
    for args in ((Made,), (1,), (ValueError, None, 5), (ValueError(), 1)):
        c = coroutine()
        assert_raises(StopIteration, c.send, None)
        log.clear()
        assert_eq((thrown(c, *args)[0], log), ("RuntimeError", []))
    g = finished()
    assert_eq(thrown(g, ValueError, None, 5)[0], "TypeError")
    try:
        raise IndexError
    except IndexError:
        assert_eq(thrown(body(), Made), ("Made", (), None))
    try:
        body().throw(Made, None, tb)
    except Made as e:
        chain, t = [], e.__traceback__
        while t is not None:
            chain.append(t)
            t = t.tb_next
        assert_eq(tb in chain, True)

check()
def nested():
    check()
nested()
