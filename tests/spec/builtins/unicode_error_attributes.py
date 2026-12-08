# spec: PLS-315 21.3.6, 21.1.2, 10.3
# description: encoding, object, start, end and reason are attributes of
# each of UnicodeDecodeError, UnicodeEncodeError and UnicodeTranslateError,
# not of UnicodeError: a UnicodeError or a direct subclass of it has none of
# them, and one class's descriptor does not apply to another's instance.
from harness import *

names = ("encoding", "object", "start", "end", "reason")
class Mine(UnicodeError): pass
def missing(e, name):
    try: getattr(e, name)
    except AttributeError as x: return str(x)
for name in names:
    assert_eq(hasattr(UnicodeError, name), False)
    assert_eq(missing(UnicodeError("x"), name), f"'UnicodeError' object has no attribute '{name}'")
    assert_eq(missing(Mine(), name), f"'Mine' object has no attribute '{name}'")
    for cls in (UnicodeDecodeError, UnicodeEncodeError, UnicodeTranslateError):
        assert_eq(name in vars(cls), True)
        assert_eq(vars(cls)[name].__objclass__, cls)
decode = UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad")
encode = UnicodeEncodeError("ascii", "\xe9", 0, 1, "bad")
translate = UnicodeTranslateError("ab", 0, 1, "bad")
assert_eq([getattr(decode, n) for n in names], ["utf-8", b"\xff", 0, 1, "bad"])
assert_eq([getattr(encode, n) for n in names], ["ascii", "\xe9", 0, 1, "bad"])
assert_eq([getattr(translate, n) for n in names], [None, "ab", 0, 1, "bad"])
assert_raises(TypeError, lambda: UnicodeEncodeError.start.__get__(decode))
assert_eq(UnicodeDecodeError.start.__get__(decode), 0)
try: b"\xff".decode("utf-8")
except UnicodeError as e: assert_eq((type(e), e.encoding, e.object, e.start, e.end), (UnicodeDecodeError, "utf-8", b"\xff", 0, 1))
