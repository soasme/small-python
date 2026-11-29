# spec: PLS-315 13.16.3, 27.2.2
# description: a throw of GeneratorExit with arguments throw() refuses,
# a traceback that is not one, into a yield from whose iterator has no
# close, a builtin subclass's instance, a plain instance or a list
# iterator, raises the TypeError from the throw() call without resuming
# the generator, which stays suspended: its next next() takes the
# iterator's next item. Inside functions as at module level.
from harness import *

class D(dict):
    def __iter__(self): return self
    def __next__(self): return 1

class P:
    def __iter__(self): return self
    def __next__(self): return 1

def g(d):
    r = yield from d
    yield r

def refused():
    out = []
    for d in (D(), P(), iter([1, 2])):
        it = g(d)
        next(it)
        try: it.throw(GeneratorExit, None, 5)
        except TypeError as e: out.append(str(e))
        out.append(next(it, "end"))
    return out

message = "throw() third argument must be a traceback object"
expected = [message, 1, message, 1, message, 2]

def main():
    return refused()

assert_eq(main(), expected)
assert_eq(refused(), expected)
