# spec: PLS-315 7.3.2, 7.3.3, 20.5.1
# description: A special method held as an instance whose class has no
# __get__ is called without the object, through its __call__ whatever kind
# that is (a descriptor, property, staticmethod or classmethod); a
# property whose getter is a plain class is called with the object and its
# result is called with no arguments. Such calls show no frame of their own:
# a raised exception's traceback and the callee frame's f_back skip from the
# caller to the callee.
from harness import *
log = []
def made(tag, value):
    def body(*a):
        log.append((tag, len(a)))
        return value
    return body
class Desc:
    def __init__(self, tag, value): self.tag, self.value = tag, value
    def __get__(self, o, t=None): return made(self.tag, self.value)
def holder(kind, tag, value):
    if kind == "desc": call = Desc(tag, value)
    elif kind == "prop": call = property(lambda self: made(tag, value))
    elif kind == "static": call = staticmethod(made(tag, value))
    else: call = classmethod(made(tag, value))
    return type("H" + kind, (), {"__call__": call})()
def run(kind):
    log.clear()
    class O:
        __len__ = holder(kind, "len", 3)
        __bool__ = holder(kind, "bool", False)
        __eq__ = holder(kind, "eq", "same")
        __hash__ = holder(kind, "hash", 7)
        __index__ = holder(kind, "index", 9)
        __repr__ = holder(kind, "repr", "<o>")
    o = O()
    out = (len(o), bool(o), o == 1, hash(o), int.__index__(9) == o.__index__(), operator_index(o), repr(o))
    return out, list(log)
def operator_index(o): return [10, 11, 12, 13, 14, 15, 16, 17, 18, 19][o]
class Result:
    def __init__(self, o): log.append(("init", type(o).__name__))
    def __call__(self, *a):
        log.append(("call", len(a)))
        return 4
class Fails:
    def __init__(self, o): raise ValueError("boom")
class P:
    __len__ = property(Result)
class Q:
    __len__ = property(Fails)
def caller():
    return len(Q())
def frames():
    try: caller()
    except ValueError as e:
        tb, names = e.__traceback__, []
        while tb.tb_next:
            names.append(tb.tb_frame.f_code.co_name); tb = tb.tb_next
        names.append(tb.tb_frame.f_code.co_name)
        return names, tb.tb_frame.f_back.f_code.co_name
log.clear()
plain = (len(P()), bool(P()), list(log))
out = [run(k) for k in ("desc", "prop", "static", "class")] + [plain, frames()]
expected = [((3, False, 'same', 7, True, 19, '<o>'),
  [('len', 0), ('bool', 0), ('eq', 1), ('hash', 0), ('index', 0), ('index', 0), ('repr', 0)]),
 ((3, False, 'same', 7, True, 19, '<o>'),
  [('len', 0), ('bool', 0), ('eq', 1), ('hash', 0), ('index', 0), ('index', 0), ('repr', 0)]),
 ((3, False, 'same', 7, True, 19, '<o>'),
  [('len', 0), ('bool', 0), ('eq', 1), ('hash', 0), ('index', 0), ('index', 0), ('repr', 0)]),
 ((3, False, 'same', 7, True, 19, '<o>'),
  [('len', 1), ('bool', 1), ('eq', 2), ('hash', 1), ('index', 1), ('index', 1), ('repr', 1)]),
 (4, True, [('init', 'P'), ('call', 0), ('init', 'P'), ('call', 0)]),
 (['frames', 'caller', '__init__'], 'caller')]
assert_eq(out, expected)
