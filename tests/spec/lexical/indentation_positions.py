# spec: PLS-315 12.3, 18.2.2, 18.2.1
# description: a DEDENT where a statement is incomplete raises
# IndentationError "unexpected unindent" at the 0-based column just past the
# new line's indentation, or at the end of input just past the last line,
# with an end_offset of -1; an error at the ENDMARKER reports the last line
# with an offset and end_offset of 0; an unexpected INDENT reports its
# 0-based column the same way.
from harness import *

def where(source, exception=SyntaxError):
    error = assert_syntax_error(source, exception=exception)
    return type(error).__name__, error.msg, error.lineno, error.offset, error.end_lineno, error.end_offset, error.text

U = "unexpected unindent"
assert_eq(where("try:\n    @o\ndef g(): pass\n", IndentationError), ("IndentationError", U, 3, 0, 3, -1, "def g(): pass\n"))
assert_eq(where("if 1:\n  if 1:\n    @d\n  x\n", IndentationError), ("IndentationError", U, 4, 2, 4, -1, "  x\n"))
assert_eq(where("if 1:\n    if 1:\n        @d\n    xy = 1\n", IndentationError), ("IndentationError", U, 4, 4, 4, -1, "    xy = 1\n"))
assert_eq(where("if 1:\n  @d\n", IndentationError), ("IndentationError", U, 2, 5, 2, -1, "  @d\n"))
assert_eq(where("if 1:\n  @d", IndentationError), ("IndentationError", U, 2, 5, 2, -1, "  @d\n"))
assert_eq(where("if 1:\n  @d\n\n\n", IndentationError), ("IndentationError", U, 4, 1, 4, -1, "\n"))
assert_eq(where("class A:\n  @d\n  # c\n", IndentationError), ("IndentationError", U, 3, 6, 3, -1, "  # c\n"))
assert_eq(where("@d\n"), ("SyntaxError", "invalid syntax", 1, 0, 1, 0, "@d\n"))
assert_eq(where("@d"), ("SyntaxError", "invalid syntax", 1, 0, 1, 0, "@d\n"))
assert_eq(where("@d\n# c\n"), ("SyntaxError", "invalid syntax", 2, 0, 2, 0, "# c\n"))
assert_eq(where("x = 1\n@d\n"), ("SyntaxError", "invalid syntax", 2, 0, 2, 0, "@d\n"))
assert_eq(where("if 1:\n  pass\n@d\n"), ("SyntaxError", "invalid syntax", 3, 0, 3, 0, "@d\n"))
assert_eq(where("x = 1\n  y = 2\n", IndentationError), ("IndentationError", "unexpected indent", 2, 2, 2, -1, "  y = 2\n"))
