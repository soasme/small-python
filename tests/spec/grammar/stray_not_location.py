# spec: PLS-315 18.2.2
# description: a not after an operand that no in follows is consumed as
# the start of not in, so the invalid syntax is located at the next token;
# a not that begins an operand is not consumed so.
from harness import *

def place(source):
    error = assert_syntax_error(source)
    return error.msg, error.lineno, error.offset, error.end_lineno, error.end_offset

syntax = "invalid syntax"
for source, at in (("a not b", (1, 7, 1, 8)), ("x = a not b", (1, 11, 1, 12)), ("if a not b: pass", (1, 10, 1, 11)),
                   ("a not", (1, 6, 1, 7)), ("(a) not b", (1, 9, 1, 10)), ("a not not b", (1, 7, 1, 10)),
                   ("1 not b", (1, 7, 1, 8)), ("a.b not c", (1, 9, 1, 10)), ("a not in b not c", (1, 16, 1, 17)),
                   ("not a not b", (1, 11, 1, 12))):
    assert_eq(place(source), (syntax,) + at, source)
assert_eq(place("f(a not b)")[0], "invalid syntax. Perhaps you forgot a comma?")
assert_eq(place("a + not b")[0], "'not' after an operator must be parenthesized")
