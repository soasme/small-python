# spec: PLS-315 21.4.1, 21.1.6
# description: An exception group, or an ImportError with a name or path,
# shown inside a container by repr(), str(), print(), format(), an
# f-string's conversion, % or ascii() calls its parts' Python __repr__
# methods in order, as its own repr does; a __repr__'s exception propagates.
from harness import *

log = []

class P:
    def __init__(self, v, fail=False): self.v, self.fail = v, fail
    def __repr__(self):
        for _ in range(2): pass
        log.append(self.v)
        if self.fail: raise KeyError("r")
        return f"P{self.v}"

class Q(str):
    def __repr__(self):
        log.append("q")
        return "Q!"

class Seq:
    def __init__(self): self.items = [KeyError(1)]
    def __len__(self): return len(self.items)
    def __getitem__(self, i): return self.items[i]
    def __repr__(self): return "Seq!"

class Out:
    def __init__(self): self.parts = []
    def write(self, s): self.parts.append(s)

def shown(f):
    del log[:]
    try: return f(), log[:]
    except Exception as e: return type(e).__name__, str(e), log[:]

def printed(*values):
    out = Out()
    print(*values, file=out)
    return "".join(out.parts)

def main():
    g = lambda: ExceptionGroup("m", [ValueError(P(1)), KeyError(P(2))])
    i = lambda: ImportError("x", name=P(3), path=P(4))
    return [shown(lambda: repr([g()])), shown(lambda: repr((1, [i()]))), shown(lambda: str({1: g()})),
            shown(lambda: printed([g()], [i()])), shown(lambda: f"{[g()]!r} {[i()]!s}"), shown(lambda: format([g()])),
            shown(lambda: "%r" % ([i()],)), shown(lambda: ascii([g()])),
            shown(lambda: repr([ExceptionGroup(Q("m"), Seq())])), shown(lambda: repr([ExceptionGroup("n", [ImportError(name=P(5))])])),
            shown(lambda: repr([ExceptionGroup("f", [ValueError(P(6, True))])]))]

assert_eq(main(), [("[ExceptionGroup('m', [ValueError(P1), KeyError(P2)])]", [1, 2]), ("(1, [ImportError('x', name=P3, path=P4)])", [3, 4]), ("{1: ExceptionGroup('m', [ValueError(P1), KeyError(P2)])}", [1, 2]), ("[ExceptionGroup('m', [ValueError(P1), KeyError(P2)])] [ImportError('x', name=P3, path=P4)]\n", [1, 2, 3, 4]), ("[ExceptionGroup('m', [ValueError(P1), KeyError(P2)])] [ImportError('x', name=P3, path=P4)]", [1, 2, 3, 4]), ("[ExceptionGroup('m', [ValueError(P1), KeyError(P2)])]", [1, 2]), ("[ImportError('x', name=P3, path=P4)]", [3, 4]), ("[ExceptionGroup('m', [ValueError(P1), KeyError(P2)])]", [1, 2]), ('[ExceptionGroup(Q!, Seq!)]', ['q']), ("[ExceptionGroup('n', [ImportError(name=P5)])]", [5]), ('KeyError', "'r'", [6])])
