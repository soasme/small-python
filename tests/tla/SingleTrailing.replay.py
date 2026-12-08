# Replays SingleTrailing.tla: each case compiles the spec's statement and
# tail in the spec's mode, runs it, and compares the log, or the class of
# the error, with the model's.
FIELDS = ("program", "outcome")
CASES = ""  # filled in by tests/tla_check.py, with walks() and states()

TAILS = {"none": "", " ": " ", "  ": "  ", "\t": "\t", "#": "# c"}


def outcome(p):
    lines = ["log.append(1)"] if p["head"] == "s" else ["if 1:"] + [" log.append(2)"] * p["body"]
    source = "\n".join(lines) + "\n" + TAILS[p["tail"]]
    try:
        code = compile(source, "<input>", p["mode"])
    except SyntaxError as error:
        return (type(error).__name__, ())
    log = []
    exec(code, {"log": log})
    return ("ok", tuple(log))


check_programs(outcome)
