# spec: PLS-315 28.7, 20.4.1, 20.4.3, 28.3
# description: A built-in method checks its instance before refusing keywords; singleton __new__ refuses keywords as arguments; a frame locals proxy orders against a dict.
from harness import *

def message(call):
    return str(assert_raises(TypeError, call))

assert_eq(message(lambda: str.count(str, x=1)), "descriptor 'count' for 'str' objects doesn't apply to a 'type' object")
assert_eq(message(lambda: int.__hash__(int, x=1)), "descriptor '__hash__' requires a 'int' object but received a 'type'")
assert_eq(message(lambda: float.__round__(x=1)), "unbound method float.__round__() needs an argument")
assert_eq(message(lambda: BaseException.add_note(1, x=1)), "descriptor 'add_note' for 'BaseException' objects doesn't apply to a 'int' object")
assert_eq(message(lambda: str.count("a", x=1)), "str.count() takes no keyword arguments")
assert_eq(message(lambda: type.__or__()), "descriptor '__or__' of 'type' object needs an argument")
assert_eq(message(lambda: list.__init__()), "descriptor '__init__' of 'list' object needs an argument")

assert_eq(message(lambda: type(None).__new__(type(None), x=1)), "NoneType takes no arguments")
assert_eq(message(lambda: type(...).__new__(type(...), x=1)), "EllipsisType takes no arguments")
assert_eq(message(lambda: type(NotImplemented).__new__(int, x=1)),
          "NotImplementedType.__new__(int): int is not a subtype of NotImplementedType")
assert_eq(message(lambda: type(...).__reduce__(x=1)), "unbound method ellipsis.__reduce__() needs an argument")

class Greater(dict):
    def __gt__(self, other):
        return "reflected"
    def __ge__(self, other):
        return sorted(other) == ["a", "proxy"] and type(other) is dict
    def __eq__(self, other):
        return "equal"

def current():
    try:
        raise ValueError
    except ValueError as e:
        return e.__traceback__.tb_frame.f_back

def ordering():
    a = 1
    proxy = current().f_locals
    return proxy, [proxy.__lt__(1), proxy.__ge__(proxy), proxy <= Greater(), proxy < Greater(), proxy == Greater()]

proxy, results = ordering()
assert_eq(results[:3], [NotImplemented, NotImplemented, True])
assert_eq(results[3:], ["reflected", "equal"])
assert_eq(message(lambda: proxy < 1), "'<' not supported between instances of 'FrameLocalsProxy' and 'int'")
assert_eq(message(lambda: type(proxy).__lt__()), "descriptor '__lt__' of 'FrameLocalsProxy' object needs an argument")
