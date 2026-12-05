# spec: PLS-315 28.3
# description: evaluating a type alias's value or a type parameter's bound
# runs the program's code with no observable frame in between: f_back of
# the evaluating frame and _getframe from inside it reach the frame that
# asked for the value, _getframe counts only the program's frames, and a
# traceback lists only the program's frames.
from harness import *

def chain():
    frame, names = host.frame(1), []
    while frame is not None:
        names.append(frame.f_code.co_name)
        frame = frame.f_back
    return names

def callers():
    return [host.frame(i).f_code.co_name for i in range(3)]

def outer():
    type Alias = (chain(), callers())
    def generic[T: [chain(), callers()]](): pass
    return Alias.__value__, generic.__type_params__[0].__bound__

alias, bound = outer()
assert_eq(alias, (["Alias", "outer", "<module>"], ["callers", "Alias", "outer"]))
assert_eq(bound, [["T", "outer", "<module>"], ["callers", "T", "outer"]])

def too_deep():
    depth = len(chain())
    e = assert_raises(ValueError, host.frame, depth + 1)
    assert_eq(str(e), "call stack is not deep enough")
    return depth

type Deep = too_deep()
assert_eq(Deep.__value__, 3)

type Broken = 1 / 0
try:
    Broken.__value__
except ZeroDivisionError as e:
    names, tb = [], e.__traceback__
    while tb is not None:
        names.append(tb.tb_frame.f_code.co_name)
        tb = tb.tb_next
    assert_eq(names, ["<module>", "Broken"])
