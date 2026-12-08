# spec: PLS-315 26.1, 7.3.2
# description: Membership in dictionary key and item views hashes the probe
# with its __hash__ special method, which a property or a descriptor's
# Python __get__ may supply; the result decides membership and item-view
# equality, and exceptions from the read or the call propagate.
from harness import *
log = []
class Dsc:
    def __init__(s, f): s.f = f
    def __get__(s, o, t): log.append("get"); return s.f.__get__(o, t)
class V:
    def __init__(s, v): s.v = v
    def __eq__(s, o): return isinstance(o, V) and s.v == o.v
class P(V):
    __hash__ = property(lambda s: lambda: log.append("property") or hash(s.v))
class D(V):
    __hash__ = Dsc(lambda s: hash(s.v))
class Bad(V):
    __hash__ = property(lambda s: 1 / 0)
def check():
    for K in (P, D):
        del log[:]
        d = {K(1): 1}
        assert_eq([K(1) in d.keys(), K(2) in d.keys(), (K(1), 1) in d.items(), (K(1), 2) in d.items(),
                   {K(1): 1}.items() == {K(1): 1}.items()], [True, False, True, False, True])
        assert_eq(bool(log), True)
    try: Bad(1) in {1: 1}.keys()
    except ZeroDivisionError: pass
    else: raise AssertionError("no error")
check()
def local():
    check()
local()
