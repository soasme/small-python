# spec: PLS-315 21.4.1, 7.3.1, 7.3.2
# description: BaseExceptionGroup accepts any value whose type has
# __getitem__ without reading it, takes the repr of a sequence that is not
# a list or tuple, then a tuple of its elements, so a Python __repr__,
# __getitem__ or __iter__, a descriptor __repr__ and their errors behave
# as Python calls, before a subclass's __init__ runs.
from harness import *
L = []
class R:
    def __getitem__(s, i): L.append(("gi", i)); return [ValueError(1), TypeError(2)][i]
    def __len__(s): return 2
    def __repr__(s): L.append("repr"); return "R!"
class Bad:
    def __getitem__(s, i): return [ValueError(1)][i]
    def __repr__(s): return 5
class DR:
    class G:
        def __get__(s, o, t): L.append("get"); return lambda: "DR!"
    __repr__ = G()
    def __getitem__(s, i): return [KeyError(1)][i]
class It:
    def __getitem__(s, i): return 0
    def __iter__(s): raise LookupError("it")
class Gi:
    def __getitem__(s, i): raise OSError(i)
class PropItem:
    __getitem__ = property(lambda s: (L.append("read"), lambda i: [ValueError(1)][i])[1])
    def __iter__(s): return iter([ValueError(2)])
class NoItem:
    def __iter__(s): return iter([ValueError(3)])
class Sub(ExceptionGroup):
    def __init__(s, *a): L.append("init"); super().__init__(*a)
def run(f):
    try: r = f()
    except Exception as e: r = type(e).__name__ + ": " + str(e)
    taken = list(L); L.clear()
    return r, taken
def check():
    reads = ["repr", ("gi", 0), ("gi", 1), ("gi", 2)]
    assert_eq(run(lambda: repr(ExceptionGroup("m", R()))), ("ExceptionGroup('m', R!)", reads))
    assert_eq(run(lambda: ExceptionGroup("m", Bad())), ("TypeError: Bad.__repr__() must return a str, not int", []))
    assert_eq(run(lambda: repr(ExceptionGroup("m", DR()))), ("ExceptionGroup('m', DR!)", ["get"]))
    assert_eq(run(lambda: ExceptionGroup("m", It())), ("LookupError: it", []))
    assert_eq(run(lambda: ExceptionGroup("m", Gi())), ("OSError: 0", []))
    g, taken = run(lambda: ExceptionGroup("m", PropItem()))
    assert_eq((type(g.exceptions[0]), g.exceptions[0].args, taken), (ValueError, (2,), []))
    assert_eq(run(lambda: ExceptionGroup("m", NoItem())), ("TypeError: second argument (exceptions) must be a sequence", []))
    assert_eq(run(lambda: repr(Sub("m", R()))), ("Sub('m', R!)", reads + ["init"]))
    assert_eq(run(lambda: str(BaseExceptionGroup("m", R()))), ("m (2 sub-exceptions)", reads))
check()
def local():
    check()
local()
