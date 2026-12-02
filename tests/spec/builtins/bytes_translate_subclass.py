# spec: PLS-315 24.3
# description: bytes.translate takes a bytes subclass's own bytes as its
# table and deleted bytes without calling its __buffer__, while
# bytearray.translate, and bytes.translate of a bytearray subclass, ask
# for the buffer.
from harness import *

calls = []
class B(bytes):
    def __buffer__(self, flags):
        calls.append("B")
        return memoryview(b"zz")
class BA(bytearray):
    def __buffer__(self, flags):
        calls.append("BA")
        return memoryview(b"qq")

def main():
    t = bytes(range(256))
    return [b"abz".translate(None, B(b"a")), b"abz".translate(B(t), b"b"), list(calls),
            bytearray(b"abz").translate(None, B(b"a")), b"abq".translate(None, BA(b"a")),
            B(b"az").translate(None, b"z"), calls]

assert_eq(main(), [b'bz', b'az', [], bytearray(b'ab'), b'ab', b'a', ['B', 'BA']])
