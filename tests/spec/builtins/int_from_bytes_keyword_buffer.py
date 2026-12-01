# spec: PLS-315 22.1.5, 24.4.1, 24.4.2
# description: int.from_bytes given its bytes by keyword or position reads a Python
# __buffer__ exporter's buffer: without a __release_buffer__, with one,
# which runs after the copy and before a subclass's call, and with one
# that raises, which is unraisable; byteorder and signed apply to the
# copy. Inside functions as at module level.
from harness import *

log = []

class Plain:
    def __buffer__(self, flags):
        for _ in (): pass
        log.append("get")
        return memoryview(b"\x01\xff")

class Released(Plain):
    def __release_buffer__(self, view):
        for _ in (): pass
        log.append(("release", bytes(view)))

class Failing(Plain):
    def __release_buffer__(self, view):
        for _ in (): pass
        log.append("fail")
        raise KeyError("release")

class Mine(int):
    def __new__(cls, value):
        for _ in (): pass
        log.append(("new", value))
        return int.__new__(cls, value)

def logged(call):
    del log[:]
    result = call()
    return result, type(result).__name__, list(log)

def cases():
    return [logged(lambda: int.from_bytes(bytes=Plain())),
            logged(lambda: int.from_bytes(bytes=Released(), byteorder="little")),
            logged(lambda: int.from_bytes(bytes=Failing(), signed=True)),
            logged(lambda: Mine.from_bytes(bytes=Released())),
            logged(lambda: Mine.from_bytes(Released())),
            logged(lambda: Mine.from_bytes(Released(), "little"))]

expected = [(511, "int", ["get"]),
            (65281, "int", ["get", ("release", b"\x01\xff")]),
            (511, "int", ["get", "fail"]),
            (511, "Mine", ["get", ("release", b"\x01\xff"), ("new", 511)]),
            (511, "Mine", ["get", ("release", b"\x01\xff"), ("new", 511)]),
            (65281, "Mine", ["get", ("release", b"\x01\xff"), ("new", 65281)])]

def main():
    return cases()

assert_eq(main(), expected)
assert_eq(cases(), expected)
