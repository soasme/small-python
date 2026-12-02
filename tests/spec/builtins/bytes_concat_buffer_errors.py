# spec: PLS-315 24.3, 24.4.1
# description: A bytes or bytearray concatenation, + or +=, also called as
# __add__ or of a subclass, whose right operand's buffer request raises any
# exception raises "can't concat" in its place. A class taking bytearray's
# or memoryview's __buffer__ as its own raises that method's descriptor
# TypeError for an instance of neither, never reading it as one.
from harness import *

class P:
    def __buffer__(self, flags): raise ValueError("x")
class T:
    def __buffer__(self, flags): raise TypeError("own")
class BS(bytes): pass
class M:
    __buffer__ = memoryview.__buffer__
class B:
    __buffer__ = bytearray.__buffer__

def iadd(a, b):
    a += b
    return a

def outcome(f):
    try: return f()
    except Exception as e: return (type(e).__name__, str(e))

def main():
    cases = [lambda: b"x" + P(), lambda: bytearray(b"x") + P(), lambda: iadd(bytearray(b"x"), P()),
             lambda: bytes.__add__(b"x", P()), lambda: bytearray(b"x").__add__(P()), lambda: BS(b"x") + P(),
             lambda: b"x" + T(), lambda: iadd(b"x", T()), lambda: bytes(P())]
    for o in (M(), B()):
        for _ in range(3):
            cases += [lambda o=o: bytes(o), lambda o=o: b"x" + o, lambda o=o: bytes(memoryview(o))]
    return [outcome(f) for f in cases]

assert_eq(main(), [('TypeError', "can't concat P to bytes"), ('TypeError', "can't concat P to bytearray"), ('TypeError', "can't concat P to bytearray"), ('TypeError', "can't concat P to bytes"), ('TypeError', "can't concat P to bytearray"), ('TypeError', "can't concat P to BS"), ('TypeError', "can't concat T to bytes"), ('TypeError', "can't concat T to bytes"), ('ValueError', 'x'), ('TypeError', "descriptor '__buffer__' requires a 'memoryview' object but received a 'M'"), ('TypeError', "can't concat M to bytes"), ('TypeError', "descriptor '__buffer__' requires a 'memoryview' object but received a 'M'"), ('TypeError', "descriptor '__buffer__' requires a 'memoryview' object but received a 'M'"), ('TypeError', "can't concat M to bytes"), ('TypeError', "descriptor '__buffer__' requires a 'memoryview' object but received a 'M'"), ('TypeError', "descriptor '__buffer__' requires a 'memoryview' object but received a 'M'"), ('TypeError', "can't concat M to bytes"), ('TypeError', "descriptor '__buffer__' requires a 'memoryview' object but received a 'M'"), ('TypeError', "descriptor '__buffer__' requires a 'bytearray' object but received a 'B'"), ('TypeError', "can't concat B to bytes"), ('TypeError', "descriptor '__buffer__' requires a 'bytearray' object but received a 'B'"), ('TypeError', "descriptor '__buffer__' requires a 'bytearray' object but received a 'B'"), ('TypeError', "can't concat B to bytes"), ('TypeError', "descriptor '__buffer__' requires a 'bytearray' object but received a 'B'"), ('TypeError', "descriptor '__buffer__' requires a 'bytearray' object but received a 'B'"), ('TypeError', "can't concat B to bytes"), ('TypeError', "descriptor '__buffer__' requires a 'bytearray' object but received a 'B'")])
