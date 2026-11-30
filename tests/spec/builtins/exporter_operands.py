# spec: PLS-315 24.3, 24.4.1, 24.4.2
# description: An instance whose class has a Python __buffer__ serves as
# the bytes-like value assigned to a memoryview slice and as bytes.split's
# sep given by keyword: its buffer is read and released, the method may
# loop, and its exception propagates. Inside functions as at module level.
from harness import *

log = []

class Exporter:
    def __init__(self, data): self.data = data
    def __buffer__(self, flags):
        for _ in range(2): pass
        log.append("buffer")
        if self.data == b"bad": raise ValueError("bad")
        return memoryview(self.data)
    def __release_buffer__(self, view):
        log.append("release")

def failure(f):
    try:
        f()
    except Exception as e:
        return type(e).__name__, str(e)

def uses():
    del log[:]
    m = memoryview(bytearray(b"zzz"))
    m[1:] = Exporter(b"ab")
    out = [bytes(m), b"1ab2ab3".split(sep=Exporter(b"ab")), list(log)]
    return out + [failure(lambda: b"x".split(sep=Exporter(b"bad"))), failure(lambda: m.__setitem__(slice(0, 1), Exporter(b"bad")))]

expected = [b"zab", [b"1", b"2", b"3"], ["buffer", "release", "buffer", "release"], ("ValueError", "bad"), ("ValueError", "bad")]

def main():
    return uses()

assert_eq(main(), expected)
assert_eq(uses(), expected)
