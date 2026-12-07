# spec: PLS-315 27.2.2, 13.16.3, 19.3.4
# description: throw(GeneratorExit, None, tb) with a tb that is no
# traceback, into a coroutine suspended in an await of anext() of an
# asynchronous generator, closes that await first, running the
# generator's finally clause, then raises TypeError to the caller and
# leaves the coroutine suspended; closing it later runs its own finally.
from harness import *
log = []
class Suspend:
    def __await__(self):
        yield
async def suspending():
    try:
        await Suspend()
        yield 1
    finally:
        log.append("closed")
async def awaits_anext(default):
    try:
        return await (anext(suspending(), "default") if default else anext(suspending()))
    finally:
        log.append("outer finally")

def check():
    for default in (True, False):
        log.clear()
        w = awaits_anext(default)
        w.send(None)
        assert_raises(TypeError, w.throw, GeneratorExit, None, 5)
        assert_eq((log, w.cr_suspended), (["closed"], True))
        assert_eq(w.close(), None)
        assert_eq((log, w.cr_frame), (["closed", "outer finally"], None))

check()
def nested():
    check()
nested()
