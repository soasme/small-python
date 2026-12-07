# spec: PLS-315 23.1.6
# description: str.translate with a table whose class defines a Python
# __getitem__ calls it with each character's code point, in order (how
# often for one character is Annex D's choice): an int
# result is that code point, a str is inserted, None deletes, LookupError
# keeps the character; another result raises TypeError, an int outside the
# code point range ValueError, and an error from __getitem__ propagates;
# also on a str subclass and through map().
from harness import *
log = []
class Table:
    def __getitem__(self, k):
        log.append(k)
        if k == 97: return "A"
        if k == 98: return None
        if k == 0xe9: return 0x45
        if k == 0x1f600: return "<smile>"
        raise LookupError
class Bad:
    def __getitem__(self, k): return 1.5
class Big:
    def __getitem__(self, k): return 0x110000
class Raises:
    def __getitem__(self, k): raise ZeroDivisionError
class S(str): pass

def check():
    log.clear()
    assert_eq("ab\xe9\U0001f600".translate(Table()), "AE<smile>")
    assert_eq([k for i, k in enumerate(log) if not i or log[i - 1] != k], [97, 98, 0xe9, 0x1f600])
    assert_eq("xaz".translate(Table()), "xAz")
    assert_eq(("".translate(Table()), S("ba").translate(Table())), ("", "A"))
    assert_eq(list(map("ab".translate, [Table()])), ["A"])
    assert_raises(TypeError, "a".translate, Bad())
    assert_raises(ValueError, "a".translate, Big())
    assert_raises(ZeroDivisionError, "a".translate, Raises())

check()
def nested():
    check()
nested()
