# spec: PLS-315 21.1.6, 25.2
# description: BaseException.__repr__ shows a lone argument's repr in
# parentheses, or else the args tuple's, calling Python __repr__ methods in
# order, also for an exception inside a container or reached by super() or
# through the class; a recursive args tuple shows as (...), an exception
# whose lone argument is itself raises RecursionError, an ImportError adds
# its name and path, and a __repr__'s exception propagates.
from harness import *

log = []

class P:
    def __init__(self, v, fail=False): self.v, self.fail = v, fail
    def __repr__(self):
        for _ in range(2): pass
        log.append(self.v)
        if self.fail: raise KeyError("r")
        return f"P{self.v}"

class E(Exception): pass

class Self(Exception):
    def __init__(self): self.args = (self, P(1))

class Alone(Exception):
    def __init__(self): self.args = (self,)

class Listed(Exception):
    def __init__(self): self.args = ([self],)

class Super(Exception):
    def __repr__(self): return "S:" + super().__repr__()

def shown(f):
    del log[:]
    try: return f(), log[:]
    except RecursionError: return "RecursionError", log[:3]
    except Exception as e: return type(e).__name__, str(e), log[:]

def main():
    return [shown(lambda: repr(E(P(1)))), shown(lambda: repr(E(P(1), P(2)))), shown(lambda: repr(E())),
            shown(lambda: repr([KeyError(P(1)), ValueError(P(2), 3)])), shown(lambda: str({0: E(P(1))})),
            shown(lambda: f"{[E(P(1))]}"), shown(lambda: ascii((E(P(1), "\xe9"),))), shown(lambda: "%r" % E(P(1))),
            shown(lambda: repr(Self())), shown(lambda: repr([Self()])), shown(lambda: BaseException.__repr__(Self())),
            shown(lambda: repr(Listed())), shown(lambda: repr(Alone())),
            shown(lambda: repr(Super(P(1), P(2)))), shown(lambda: BaseException.__repr__(E(P(1)))),
            shown(lambda: repr(ImportError(P(1), name=P(2), path=P(3)))), shown(lambda: repr(ImportError(path=P(1)))),
            shown(lambda: repr([E(P(1), P(2, True), P(3))])), shown(lambda: repr(E(P(1, True))))]

expected = [("E(P1)", [1]), ("E(P1, P2)", [1, 2]), ("E()", []),
            ("[KeyError(P1), ValueError(P2, 3)]", [1, 2]), ("{0: E(P1)}", [1]),
            ("[E(P1)]", [1]), ("(E(P1, '\\xe9'),)", [1]), ("E(P1)", [1]),
            ("Self(Self(...), P1)", [1]), ("[Self(Self(...), P1)]", [1]), ("Self(Self(...), P1)", [1]),
            ("Listed([Listed([...])])", []), ("RecursionError", []),
            ("S:Super(P1, P2)", [1, 2]), ("E(P1)", [1]),
            ("ImportError(P1, name=P2, path=P3)", [1, 2, 3]), ("ImportError(path=P1)", [1]),
            ("KeyError", "'r'", [1, 2]), ("KeyError", "'r'", [1])]

assert_eq(main(), expected)
