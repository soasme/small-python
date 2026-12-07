# spec: PLS-315 28.4, 20.6
# description: calling a method object whose function is a staticmethod, a
# staticmethod subclass instance or another method object calls the wrapped
# function with the method's self first, then the arguments.
from harness import *
log = []
class C:
    @staticmethod
    def sm(*args):
        log.append(args)
        return args
    def f(self): pass
class S(staticmethod): pass
M = type(C().f)
sm = C.__dict__["sm"]
ss = S(sm.__func__)

def check():
    log.clear()
    assert_eq(M(sm, 2)(1), (2, 1))
    assert_eq(M(sm, 2)(), (2,))
    assert_eq(M(ss, 4)(5), (4, 5))
    assert_eq(M(M(sm, 1), 2)(3), (1, 2, 3))
    assert_eq([M(sm, i)() for i in range(2)], [(0,), (1,)])
    assert_eq(log, [(2, 1), (2,), (4, 5), (1, 2, 3), (0,), (1,)])
    assert_eq(M(staticmethod(max), 2)(3), 3)
    assert_raises(TypeError, M(staticmethod(len), 2), 3)

check()
def nested():
    check()
nested()
