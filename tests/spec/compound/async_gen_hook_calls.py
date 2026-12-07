# spec: PLS-315 27.5.4, B.5.1
# description: The firstiter hook runs once, before the body, on whichever
# operation first iterates an asynchronous generator: async for, an async
# comprehension, anext() with or without a default, __anext__ through the
# type; an exception it raises comes out of that operation, and the next one
# runs the body without calling it again. The finalizer installed at that
# first iteration is the one called, also by an explicit __del__, also when
# the generator is collected in a cycle; an exception it raises is reported,
# not raised. Hooks written in Python or builtin, inside functions as at
# module level; a hook that takes no argument raises TypeError like one
# that fails.
from harness import *

def step(awaitable):
    try:
        awaitable.send(None)
    except StopIteration as e:
        return e.value
    fail("the awaitable suspended")

log = []
async def agen(n=2):
    log.append("body")
    for i in range(n):
        yield i

def first(g):
    log.append("first")
def finalize(g):
    log.append(("finalize", g.__name__))
def failing(g):
    log.append("failing")
    raise KeyError("first")

hooks = host.async_gen_hooks()
if hooks is not None:
    saved = hooks
    try:
        host.set_async_gen_hooks(first, finalize)
        async def iterate():
            out = [x async for x in agen()]
            async for x in agen(1):
                out.append(x)
            out.append(await anext(agen()))
            out.append(await anext(agen(0), "default"))
            g = agen()
            out.append(step(type(g).__anext__(g)))
            return out
        def run():
            log.clear()
            assert_eq(step(iterate()), [0, 1, 0, 0, "default", 0])
            assert_eq([e for e in log if e in ("first", "body")], ["first", "body"] * 5)
        run()
        run()

        host.set_async_gen_hooks(failing, finalize)
        async def failures():
            out = []
            for kind in range(4):
                g = agen()
                try:
                    if kind == 0:
                        [x async for x in g]
                    elif kind == 1:
                        async for x in g:
                            pass
                    elif kind == 2:
                        await anext(g)
                    else:
                        await anext(g, "default")
                except (KeyError, TypeError) as e:
                    out.append(type(e).__name__)
                out.append(await anext(g))
            return out
        log.clear()
        assert_eq(step(failures()), ["KeyError", 0] * 4)
        assert_eq(log.count("failing"), 4)
        host.set_async_gen_hooks(len, finalize)
        assert_eq(step(failures()), ["TypeError", 0] * 4)
        host.set_async_gen_hooks(lambda: None, finalize)
        assert_eq(step(failures()), ["TypeError", 0] * 4)

        host.set_async_gen_hooks(first, finalize)
        def deleted():
            g = agen()
            step(g.__anext__())
            host.set_async_gen_hooks(None, None)
            log.clear()
            assert_eq(g.__del__(), None)
            f = g.__del__
            f()
            type(g).__del__(g)
            assert_eq(log, [("finalize", "agen")] * 3)
            host.set_async_gen_hooks(first, finalize)
        deleted()

        reported = []
        host.set_unraisable_hook(lambda error: reported.append(type(error).__name__))
        def broken(g):
            raise ValueError("finalize")
        host.set_async_gen_hooks(first, broken)
        g = agen()
        step(g.__anext__())
        assert_eq(g.__del__(), None)
        assert_eq(reported, ["ValueError"])
        host.set_async_gen_hooks(first, finalize)

        def cyclic():
            box = []
            async def held():
                hold = box
                yield 1
            g = held()
            box.append(g)
            step(g.__anext__())
            log.clear()
        cyclic()
        host.collect()
        assert_eq(log, [("finalize", "held")])
    finally:
        host.set_async_gen_hooks(*saved)
