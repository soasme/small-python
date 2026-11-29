# spec: PLS-315 13.16.3
# description: a yield from's iterator whose throw and close are native
# callables, class attributes no instance binds: throw() is called with
# the throw's arguments as given, a class or an instance, and what it
# returns is the value the delegating generator yields; close() is called
# with none before GeneratorExit is raised in the generator, which a
# handler there sees. Inside functions as at module level.
from harness import *

class D:
    def __iter__(self): return self
    def __next__(self): return 1
    throw = repr
    close = list

log = []

def g():
    try:
        r = yield from D()
    except GeneratorExit:
        log.append("exit")
        raise
    yield ("after", r)

def thrown():
    del log[:]
    it = g()
    first = next(it)
    values = [first, it.throw(ValueError), it.throw(ValueError("v")), it.throw(KeyError)]
    values.append(it.close())
    return values, list(log)

expected = ([1, "<class 'ValueError'>", "ValueError('v')", "<class 'KeyError'>", None], ["exit"])

def main():
    return thrown()

assert_eq(main(), expected)
assert_eq(thrown(), expected)
