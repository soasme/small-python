# spec: PLS-315 15.5
# description: with_stmt tries its parenthesized form first; parentheses
# that enclose no with_items (a starred item, a yield, a generator
# expression, nothing) begin the single expression of the second form.
from harness import *

class Manager:
    def __init__(self, log, name): self.log, self.name = log, name
    def __enter__(self): self.log.append("enter " + self.name); return self.name
    def __exit__(self, *exc): self.log.append("exit " + self.name)

log = []
a, b = Manager(log, "a"), Manager(log, "b")
with (a, b):
    pass
assert_eq(log, ["enter a", "enter b", "exit b", "exit a"], "grouped items")

def entered(source, names):
    try:
        exec(compile(source, "s", "exec"), names)
    except TypeError:
        return "TypeError"
    return "ran"

assert_eq(entered("with (a, *b): pass", {"a": 1, "b": [2]}), "TypeError", "a starred item makes one tuple")
assert_eq(entered("with (*b,): pass", {"b": [2]}), "TypeError", "a leading star")
assert_eq(entered("with (x for x in b): pass", {"b": [2]}), "TypeError", "a generator expression")
assert_eq(entered("with (): pass", {}), "TypeError", "empty parentheses")
assert_eq(entered("with (a, b): pass", {"a": a, "b": b}), "ran", "plain items stay grouped")
assert_eq(entered("with (a, *b) as c: pass", {"a": 1, "b": [2]}), "TypeError", "starred tuple with as")
compile("def f():\n    with (yield x): pass\n", "s", "exec")
assert_eq(assert_syntax_error("with (yield): pass").msg, "'yield' outside function")
error = assert_syntax_error("with (a as b, *c): pass")
assert_eq((error.msg, error.offset), ("invalid syntax", 15), "an as keeps the grouped form")
assert_eq(assert_syntax_error("with (a, **b): pass").msg, "cannot use dict unpacking here")
