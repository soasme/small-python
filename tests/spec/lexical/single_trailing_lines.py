# spec: PLS-315 12.3, 17.6.2
# description: In mode 'single', a final line of spaces and tabs without a
# newline is measured for indentation at any depth (an INDENT, a DEDENT or
# a mismatch), and after other tokens it, or a final comment-only line,
# ends in an empty NEWLINE that cannot begin a statement: "invalid syntax"
# at offset 0 of that line. After a line of simple statements the rest
# may be such lines; after a compound one an INDENT is unexpected. Modes
# 'exec' and 'eval' treat the same lines as blank.
from harness import *

def check(source, mode="single"):
    try:
        compile(source, "s", mode)
        return "ok"
    except SyntaxError as e:
        return (type(e).__name__, e.msg, e.lineno, e.offset, e.end_lineno, e.end_offset)

cases = ['if x:\n  ', '@d\n  ', 'try:\n  pass\n  ', 'x\n  ', 'x = 1\n\t', 'if x:\n  y\n  ', 'if x:\n  y\n ',
         'x\n  # c', 'if x:\n  y\n  # c', 'if x:\n  y\n# c', '@d\n# c', 'if x:\n  # c', 'x; y\n  ', 'x\n\n  # c',
         'class A: pass\n  ', 'if x: pass\n# c', 'x\ny\n  ', 'if x:\n  if y:\n    z\n  ', 'if x:\n  if y:\n    z\n ',
         'def f():\n  ', 'x\n\x0c ']
out = [(source, check(source)) for source in cases]
out += [(source, check(source, "exec"), check(source, "eval")) for source in ['if x:\n  ', 'x\n  ', 'if x:\n  y\n  ']]

expected = [('if x:\n  ', ('SyntaxError', 'invalid syntax', 2, 0, 2, 0)),
 ('@d\n  ', ('IndentationError', 'unexpected indent', 2, 2, 2, -1)),
 ('try:\n  pass\n  ', ('SyntaxError', 'invalid syntax', 3, 0, 3, 0)),
 ('x\n  ', 'ok'),
 ('x = 1\n\t', 'ok'),
 ('if x:\n  y\n  ', ('SyntaxError', 'invalid syntax', 3, 0, 3, 0)),
 ('if x:\n  y\n ', ('IndentationError', 'unindent does not match any outer indentation level', 3, 1, 3, -1)),
 ('x\n  # c', 'ok'),
 ('if x:\n  y\n  # c', ('SyntaxError', 'invalid syntax', 3, 0, 3, 0)),
 ('if x:\n  y\n# c', ('SyntaxError', 'invalid syntax', 3, 0, 3, 0)),
 ('@d\n# c', ('SyntaxError', 'invalid syntax', 2, 0, 2, 0)),
 ('if x:\n  # c',
  ('IndentationError', "expected an indented block after 'if' statement on line 1", 2, 5, 2, -1)),
 ('x; y\n  ', 'ok'),
 ('x\n\n  # c', 'ok'),
 ('class A: pass\n  ', ('IndentationError', 'unexpected indent', 2, 2, 2, -1)),
 ('if x: pass\n# c', 'ok'),
 ('x\ny\n  ', ('SyntaxError', 'multiple statements found while compiling a single statement', 1, 2, 1, 3)),
 ('if x:\n  if y:\n    z\n  ', ('SyntaxError', 'invalid syntax', 4, 0, 4, 0)),
 ('if x:\n  if y:\n    z\n ',
  ('IndentationError', 'unindent does not match any outer indentation level', 4, 1, 4, -1)),
 ('def f():\n  ', ('SyntaxError', 'invalid syntax', 2, 0, 2, 0)),
 ('x\n\x0c ', 'ok'),
 ('if x:\n  ',
  ('IndentationError', "expected an indented block after 'if' statement on line 1", 2, 3, 2, -1),
  ('SyntaxError', 'invalid syntax', 1, 1, 1, 3)),
 ('x\n  ', 'ok', ('IndentationError', 'unexpected indent', 2, 2, 2, -1)),
 ('if x:\n  y\n  ', 'ok', ('SyntaxError', 'invalid syntax', 1, 1, 1, 3))]
assert_eq(out, expected)
