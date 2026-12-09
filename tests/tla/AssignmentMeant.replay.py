# Replays AssignmentMeant.tla: each case compiles an assignment whose
# target cannot be assigned and gives its SyntaxError's message.
FIELDS = ("program", "outcome")
CASES = ""  # filled in by tests/tla_check.py, with walks() and states()

SOURCES = {"call": "f() = 1", "genexp": "(x for x in y) = 1", "grouped genexp": "((x for x in y)) = 1", "tuple": "(a, f()) = 1",
           "chained": "a = (x for x in y), c = 1", "condition": "if a = 1: pass", "subject": "match a = 1:\n case 1: pass",
           "subject item": "match a, b = 1:\n case 1: pass", "subject call": "match f() = 1:\n case 1: pass",
           "guard": "match a:\n case 1 if b = 1: pass"}


def outcome(target):
    try:
        compile(SOURCES[target] + "\n", "<assign>", "exec")
    except SyntaxError as e:
        return e.msg
    return "ok"


check_programs(outcome)
