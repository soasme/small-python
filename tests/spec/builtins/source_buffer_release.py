# spec: PLS-315 19.3.10, 19.3.14, 19.3.15, 24.4.1, 24.4.2
# description: compile, eval and exec of an instance whose Python
# __buffer__ returns a view: its bytes are copied and its
# __release_buffer__ runs before the source is compiled, an error there
# unraisable; the source then runs, a function it defines included. The
# globals' check and compile's mode come before __buffer__ is called. A
# __buffer__ that raises, or returns no view, is the builtin's TypeError
# with no context. Inside functions as at module level.
from harness import *

log = []
class X:
    def __init__(self, d): self.d = d
    def __buffer__(self, flags):
        for _ in (): pass
        log.append("get")
        return memoryview(self.d)
class R(X):
    def __release_buffer__(self, view):
        for _ in (): pass
        log.append(("release", bytes(view)))
class RF(X):
    def __release_buffer__(self, view):
        for _ in (): pass
        log.append("fail")
        raise KeyError(1)
class F:
    def __buffer__(self, flags):
        for _ in (): pass
        raise ValueError("no")
class NV:
    def __buffer__(self, flags):
        for _ in (): pass
        return 1

def run(f):
    del log[:]
    try: r = f()
    except Exception as e: r = (type(e).__name__, str(e), e.__context__)
    return r, list(log)

def cases():
    ns = {}
    return [run(lambda: exec(X(b"a = 1"), ns)), ns.get("a"), run(lambda: eval(R(b"1 + 2"))), run(lambda: eval(RF(b"5"))),
            run(lambda: exec(R(b"def f():\n  return 3\nb = f()"), ns)), ns.get("b"),
            run(lambda: eval(compile(R(b"4 * 2"), "f", "eval"))), run(lambda: compile(X(b"x"), "f", "exec").co_filename),
            run(lambda: exec(F())), run(lambda: eval(NV())), run(lambda: compile(F(), "f", "exec")), run(lambda: compile(NV(), "f", "eval")),
            run(lambda: exec(X(b"1"), 5)), run(lambda: compile(X(b"1"), "f", "bad")), run(lambda: eval(X(b"1 +"))),
            run(lambda: exec(X(b""))), run(lambda: eval(X(b"  7"), {"q": 1})), run(lambda: exec(X(b"z = q"), {"q": 9}, ns)), ns.get("z"),
            run(lambda: exec(X(b"\0")))]

refused = "%s() arg 1 must be a string, bytes or %s"
expected = [(None, ["get"]), 1, (3, ["get", ("release", b"1 + 2")]), (5, ["get", "fail"]),
            (None, ["get", ("release", b"def f():\n  return 3\nb = f()")]), 3,
            (8, ["get", ("release", b"4 * 2")]), ("f", ["get"]),
            (("TypeError", refused % ("exec", "code object"), None), []), (("TypeError", refused % ("eval", "code object"), None), []),
            (("TypeError", refused % ("compile", "AST object"), None), []), (("TypeError", refused % ("compile", "AST object"), None), []),
            (("TypeError", "exec() globals must be a dict or a frozendict, not int", None), []),
            (("ValueError", "compile() mode must be 'exec', 'eval' or 'single'", None), []),
            (("SyntaxError", "invalid syntax (<string>, line 1)", None), ["get"]),
            (None, ["get"]), (7, ["get"]), (None, ["get"]), 9,
            (("SyntaxError", "source code string cannot contain null bytes", None), ["get"])]

def main():
    return cases()

assert_eq(main(), expected)
assert_eq(cases(), expected)
