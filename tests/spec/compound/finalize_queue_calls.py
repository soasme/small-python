# spec: PLS-315 27.2.4, 9.7
# description: when objects die together and the first to be finalized runs
# no Python code (an instance whose __del__ is a builtin), a later suspended
# generator's close still runs its Python finally block before the next
# statement, in the order they died (a list drops its items last to first).
from harness import *
log = []
def suspended(name):
    try:
        yield 1
    finally:
        log.append(name)
class Native:
    __del__ = dict
def started(name):
    g = suspended(name)
    next(g)
    return g

def check():
    log.clear()
    held = [started("a"), Native(), started("b"), Native()]
    held = None
    log.append("after")
    assert_eq(log, ["b", "a", "after"])

check()
def nested():
    check()
nested()
