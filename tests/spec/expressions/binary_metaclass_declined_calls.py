# spec: PLS-315 7.6.2, 13.7
# description: BinaryOp on two classes whose metaclasses differ, the left's
# defining no method for the operator, calls the right's metaclass's
# reflected method, in place too; NotImplemented or no method gives the
# TypeError, an exception propagates. A left method answering
# NotImplemented is called once, also when the right operand derives from
# a built-in type, before the TypeError.
from harness import *
log = []
class Plain(type): pass
class Reflects(type):
    def __radd__(self, other):
        log.append("radd")
        return "radd"
    def __rsub__(self, other): return NotImplemented
    def __rmul__(self, other): raise KeyError("rmul")
class Declines(type):
    def __add__(self, other):
        log.append("add")
        return NotImplemented
class Left:
    def __add__(self, other):
        log.append("left add")
        return NotImplemented
class Text(str): pass
class Items(list): pass

def check():
    x, y, z = Plain("X", (), {}), Reflects("Y", (), {}), Declines("Z", (), {})
    log.clear()
    assert_eq((x + y, z + y), ("radd", "radd"))
    w = x
    w += y
    assert_eq((w, log), ("radd", ["radd", "add", "radd", "radd"]))
    assert_raises(TypeError, lambda: x - y)
    assert_raises(KeyError, lambda: x * y)
    assert_raises(TypeError, lambda: x / y)
    for right in (Text("b"), Items([1])):
        log.clear()
        assert_raises(TypeError, lambda: Left() + right)
        assert_eq(log, ["left add"])

check()
def nested():
    check()
nested()
