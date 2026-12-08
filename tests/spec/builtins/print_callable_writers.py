# spec: PLS-315 19.3.31
# description: print() calls its file's write and flush whatever kind of
# callable the attribute reads give: a callable instance found on the class
# or the instance, a static method object, a bound method or a function.
from harness import *
out = []
class Call:
    def __init__(self, f): self.f = f
    def __call__(self, *args): return self.f(*args)
def write(text): out.append(text)
def flush(): out.append("<flush>")
class OnClass:
    write = Call(write)
    flush = Call(flush)
class Plain: pass
def check():
    files = [OnClass()]
    for w, f in ((Call(write), Call(flush)), (staticmethod(write), staticmethod(flush)), (Call(write).__call__, Call(flush).__call__),
                 (write, flush)):
        p = Plain()
        p.write, p.flush = w, f
        files.append(p)
    for file in files:
        del out[:]
        print("a", 1, sep="-", end="!", file=file, flush=True)
        assert_eq(out, ["a", "-", "1", "!", "<flush>"])
    p = Plain()
    p.write = Call(lambda text: 1 / 0)
    assert_raises(ZeroDivisionError, print, "a", file=p)
check()
def local():
    check()
local()
