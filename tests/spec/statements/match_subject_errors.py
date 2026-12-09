# spec: PLS-315 15.6, 12.2.5, 14.2
# description: A line beginning with match that parses as no statement is
# "invalid syntax" where the match grammar stops: after the subject, or after
# its colon; a starred subject needs a comma; a subject followed by NEWLINE is
# "expected ':'". A subject's own error, such as a conditional expression
# without else, is reported as such, and an '=' after the subject's last item
# or a guard suggests '==' as after an if condition. A lambda is a subject.
from harness import *

def located(source):
    error = assert_syntax_error(source)
    return error.msg, error.lineno, error.offset, error.end_lineno, error.end_offset

for source, place in (("match x y", (1, 9, 1, 10)), ("match x yé", (1, 9, 1, 11)), ("match x, y z", (1, 12, 1, 13)),
                      ("match x: pass", (1, 10, 1, 14)), ("match x if", (1, 11, 1, 12)), ("match x := 1 y", (1, 14, 1, 15)),
                      ("match *x:", (1, 9, 1, 10)), ("match *x: pass", (1, 9, 1, 10)), ("match *x | y:", (1, 13, 1, 14)),
                      ("match x.y z:\n  case 1: pass", (1, 11, 1, 12))):
    assert_eq(located(source), ("invalid syntax",) + place, source)
assert_eq(located("match x\n  case 1: pass"), ("expected ':'", 1, 8, 1, 9))
assert_eq(located("match x if y"), ("expected 'else' after 'if' expression", 1, 7, 1, 13))
assert_eq(located("match *x = 1")[0], "cannot assign to expression here. Maybe you meant '==' instead of '='?")
match, x = 1, 2
assert_eq((match * x, match(1) if 0 else match), (2, 1))
for source, place in (("match x = 1:\n  case 1: pass", (1, 7, 1, 12)), ("match x, y = 1:\n  case 1: pass", (1, 10, 1, 15)),
                      ("match x = 1", (1, 7, 1, 12)), ("match x:\n  case 1 if y = 1: pass", (2, 13, 2, 18))):
    assert_eq(located(source), ("invalid syntax. Maybe you meant '==' or ':=' instead of '='?",) + place, source)
assert_eq(located("match x.y = 1:\n  case 1: pass"), ("cannot assign to attribute here. Maybe you meant '==' instead of '='?", 1, 7, 1, 10))
match lambda: 1:
    case f if (lambda: f() == 1)():
        assert_eq(f(), 1)
    case _:
        raise AssertionError("a lambda subject")
