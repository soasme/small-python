# spec: PLS-315 17.6.2, 17.6.3, 12, 12.2.5
# description: Interactive input parses only its first statement: further text
# after a line of simple statements is "multiple statements found" at that
# line's NEWLINE, even when it would not tokenize, and a statement after a
# compound one is "invalid syntax" at its first token. Expression input reaches
# a lexical error only if its own grammar reads that far. A NEWLINE ending a
# commented line begins at the comment; "invalid syntax" at the final NEWLINE
# of eval or single input is at offset 0, and "expected ':'" there is at the
# line's length with end offset -1, as are other errors at the end of such
# input that has no final newline. Expression input never reports a
# statement's indentation error, and a stray case statement without a body is
# "expected an indented block".
from harness import *

def error(source, mode):
    try: compile(source, "s", mode)
    except SyntaxError as e: return type(e).__name__, e.msg, e.lineno, e.offset, e.end_lineno, e.end_offset
    return None

MULTIPLE = "multiple statements found while compiling a single statement"
for source, place in (("x\n  y", (1, 2, 1, 3)), ("x\n'abc", (1, 2, 1, 3)), ("x\n\\\n", (1, 2, 1, 3)), ("x\n)\n", (1, 2, 1, 3)),
                      ("x = (1,\n 2)\n3", (2, 4, 2, 5)), ("x # c\ny", (1, 3, 1, 7)), ("\n\nx\ny", (3, 2, 3, 3)), ("x; y\nz", (1, 5, 1, 6))):
    assert_eq(error(source, "single"), ("SyntaxError", MULTIPLE) + place)
for source, place in (("if 1:\n  x\ny", (3, 1, 3, 2)), ("def f(): pass\nx", (2, 1, 2, 2)), ("@d\ndef f(): pass\nx", (3, 1, 3, 2)),
                      ("class A: pass\n\n\nx", (4, 1, 4, 2))):
    assert_eq(error(source, "single"), ("SyntaxError", "invalid syntax") + place)
for source in ("x\n\n# c\n", "x\n  # c\n", "if 1:\n  x\n", "x; y", "def f():\n  pass\n  x\n"):
    assert_eq(error(source, "single"), None)
assert_eq(error("if 1:\n  x\n'abc", "single")[1], "unterminated string literal (detected at line 3)")
assert_eq(error("if 1:\n  x\n y\n", "single")[:2], ("IndentationError", "unindent does not match any outer indentation level"))
assert_eq(error("if 1:\n  x\n y\n", "eval"), ("SyntaxError", "invalid syntax", 1, 1, 1, 3))
assert_eq(error("if 1:\n  x\n y\n", "exec")[:2], ("IndentationError", "unindent does not match any outer indentation level"))
for source, place in (("1 + # c\n", (1, 5, 1, 9)), ("x = # c\n", (1, 5, 1, 9)), ("1 + # c", (1, 5, 1, 9))):
    assert_eq(error(source, "exec"), ("SyntaxError", "invalid syntax") + place)
for mode in ("eval", "single"):
    for source in ("1 +", "1 + # c", "1 +  "):
        assert_eq(error(source, mode), ("SyntaxError", "invalid syntax", 1, 0, 1, 0))
for source, place in (("if x", (1, 4, 1, -1)), ("while é # ü", (1, 11, 1, -1)), ("match x", (1, 7, 1, -1)),
                      ("try:\n  pass\nexcept E", (3, 8, 3, -1)), ("if x:\n  pass\nelif y", (3, 6, 3, -1))):
    assert_eq(error(source, "single"), ("SyntaxError", "expected ':'") + place)
    assert_eq(error(source + "\n", "single"), error(source + "\n", "exec"))
for source in ("def f()", "try"):
    assert_eq(error(source, "single"), ("SyntaxError", "expected ':'", 1, 0, 1, 0))
for source, place in (("try:\n  pass", (2, 6, 2, -1)), ("try:\n  pass\nexcept*", (3, 7, 3, -1)), ("from a import b,", (1, 16, 1, -1))):
    assert_eq(error(source, "single")[2:], place)
assert_eq(error("if x:\n  pass\n y # c", "single"), ("IndentationError", "unindent does not match any outer indentation level", 3, 6, 3, -1))
assert_eq(error("if x:\n  pass\n y é", "eval"), ("SyntaxError", "invalid syntax", 1, 1, 1, 3))
assert_eq(error("if x:\npass", "eval"), ("SyntaxError", "invalid syntax", 1, 1, 1, 3))
for source in ("for x y", "x y", "while x y"):
    assert_eq(error(source, "single"), error(source, "exec"))
for source, place in (("case x:", (1, 7, 1, -1)), ("case x if y: # c", (1, 16, 1, -1)), ("case x:\nx", (2, 1, 2, 2))):
    assert_eq(error(source, "single"), ("IndentationError", "expected an indented block") + place)
