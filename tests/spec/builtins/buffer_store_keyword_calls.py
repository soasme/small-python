# spec: PLS-315 24.3, 24.4.1, 24.4.2
# description: A slice store into a memoryview or a bytearray, and a bytes
# method given an exporter by keyword, read the value's buffer through its
# Python __buffer__, which may loop, and give it back by __release_buffer__
# once the store or call ends; __buffer__'s exception propagates, a size
# mismatch or a read-only view fails after the export, and a chained store
# keeps the value for its other targets.
from harness import *

log = []

class E:
    def __init__(self, data, fail=None): self.data, self.fail = data, fail
    def __buffer__(self, flags):
        for _ in range(2): pass
        log.append("buffer")
        if self.fail: raise self.fail
        return memoryview(self.data)
    def __release_buffer__(self, view):
        log.append("release")

class A(bytearray): pass

def attempt(f):
    del log[:]
    try: return f(), log[:]
    except Exception as e: return type(e).__name__, str(e), log[:]

def store(target, key, value):
    target[key] = value
    return bytes(target)

def chained(target, value):
    x = target[0:1] = value
    return bytes(target), x is value

def main():
    view = lambda: memoryview(bytearray(b"abc"))
    return [attempt(lambda: store(view(), slice(0, 1), E(b","))),
            attempt(lambda: store(view(), slice(0, 2), E(b","))),
            attempt(lambda: store(view().toreadonly(), slice(0, 1), E(b","))),
            attempt(lambda: store(view(), slice(0, 1), E(b",", KeyError("k")))),
            attempt(lambda: store(bytearray(b"abc"), slice(0, 1), E(b",;"))),
            attempt(lambda: store(A(b"abc"), slice(1, 3), E(b""))),
            attempt(lambda: store(bytearray(b"abc"), slice(0, 1), E(b",", KeyError("k")))),
            attempt(lambda: chained(view(), E(b","))),
            attempt(lambda: chained(bytearray(b"abc"), E(b";"))),
            attempt(lambda: b"a,b".split(sep=E(b","))),
            attempt(lambda: b"a,b,c".split(E(b","), maxsplit=1)),
            attempt(lambda: b"a,b".split(sep=E(b",", KeyError("k")))),
            attempt(lambda: b"a,b".split(sep=E(b""))),
            attempt(lambda: b"a,b".rsplit(sep=E(b","), maxsplit=0))]

done = ["buffer", "release"]
expected = [(b",bc", done), ("ValueError", "memoryview assignment: lvalue and rvalue have different structures", done),
            ("TypeError", "cannot modify read-only memory", []), ("KeyError", "'k'", ["buffer"]),
            (b",;bc", done), (b"a", done), ("KeyError", "'k'", ["buffer"]),
            ((b",bc", True), done), ((b";bc", True), done),
            ([b"a", b"b"], done), ([b"a", b"b,c"], done), ("KeyError", "'k'", ["buffer"]),
            ("ValueError", "empty separator", done), ([b"a,b"], done)]

assert_eq(main(), expected)
