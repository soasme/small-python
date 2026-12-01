# spec: PLS-315 21.4.1, 21.1.6
# description: An exception group's repr is its type's name and the repr
# of its message and exceptions, a list when given one, calling Python
# __repr__ methods in order, also by super() or through the class, while a
# later change to args is not shown; a custom sequence's saved repr is not
# read again, and a __repr__'s exception propagates.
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

class G(ExceptionGroup):
    def __repr__(self): return "G:" + super().__repr__()

class Seq:
    def __init__(self): self.items = [KeyError(P(9))]
    def __len__(self): return len(self.items)
    def __getitem__(self, i): return self.items[i]
    def __repr__(self): return "Seq!"

def shown(f):
    del log[:]
    try: return f(), log[:]
    except Exception as e: return type(e).__name__, str(e), log[:]

def main():
    changed = ExceptionGroup("c", [ValueError(P(1))])
    changed.args[1].append(KeyError())
    custom = ExceptionGroup("s", Seq())
    return [shown(lambda: repr(ExceptionGroup("g", [ValueError(P(1)), KeyError(P(2))]))),
            shown(lambda: repr(BaseExceptionGroup("b", (ValueError(P(1)),)))),
            shown(lambda: repr(ExceptionGroup(Q("m"), [ValueError(P(1))]))),
            shown(lambda: f"{ExceptionGroup('f', [ValueError(P(1))])!r}"),
            shown(lambda: BaseExceptionGroup.__repr__(ExceptionGroup("e", [ValueError(P(1))]))),
            shown(lambda: repr(G("s", [ValueError(P(1))]))), shown(lambda: repr(changed)), shown(lambda: repr(custom)),
            shown(lambda: repr(ExceptionGroup("x", [ValueError(P(1)), ValueError(P(2, True))]))),
            shown(lambda: repr([ExceptionGroup(Q("m"), [ValueError(P(1))])])), shown(lambda: repr(ExceptionGroup(Q("m"), Seq())))]

expected = [("ExceptionGroup('g', [ValueError(P1), KeyError(P2)])", [1, 2]),
            ("ExceptionGroup('b', (ValueError(P1),))", [1]),
            ("ExceptionGroup(Q!, [ValueError(P1)])", [1, "q"]),
            ("ExceptionGroup('f', [ValueError(P1)])", [1]),
            ("ExceptionGroup('e', [ValueError(P1)])", [1]),
            ("G:G('s', [ValueError(P1)])", [1]),
            ("ExceptionGroup('c', [ValueError(P1)])", [1]),
            ("ExceptionGroup('s', Seq!)", []),
            ("KeyError", "'r'", [1, 2]),
            ("[ExceptionGroup(Q!, [ValueError(P1)])]", [1, "q"]), ("ExceptionGroup(Q!, Seq!)", ["q"])]

assert_eq(main(), expected)
