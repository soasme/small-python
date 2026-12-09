# Replays BuiltinsScope.tla: each case evaluates a name in globals with the
# spec's __builtins__ and compares which object was found with the model's.
import builtins

FIELDS = ("program", "outcome")
CASES = ""  # filled in by tests/tla_check.py, with walks() and states()


def custom_len(value):
    return 99


def global_len(value):
    return 7


class Missing(dict):
    def __missing__(self, key):
        for _ in ():  # a loop: the method runs on the machine
            pass
        if key in ("len", "added_name"):
            return custom_len
        raise KeyError(key)


def lookup(p):
    namespace = {}
    if p["builtins"] == "module":
        namespace["__builtins__"] = builtins
    elif p["builtins"] == "custom":
        namespace["__builtins__"] = {"len": custom_len}
    elif p["builtins"] == "empty":
        namespace["__builtins__"] = {}
    elif p["builtins"] == "missing":
        namespace["__builtins__"] = Missing()
    if p["shadow"]:
        namespace["len"] = global_len
    name = p["name"]
    if name == "import":
        exec("import builtins as found", namespace)
        return "builtin" if namespace["found"] is __import__("builtins") else "other"
    builtins.added_name = "added"
    try:
        found = eval({"len": "len", "added": "added_name"}[name], namespace)
    finally:
        del builtins.added_name
    if found is global_len:
        return "global"
    if found is custom_len:
        return "custom"
    return "builtin" if found in (len, "added") else "other"


def built(p):
    log = []

    class Logging(dict):
        def __missing__(self, key):
            for _ in ():
                pass
            log.append(key)
            if key == "base":
                return lambda: object
            if key == "__build_class__" and not p["lacking"]:
                return builtins.__build_class__
            raise KeyError(key)

    class Key:
        def __hash__(self):
            return hash("__build_class__")

        def __eq__(self, other):
            for _ in ():
                pass
            if "eq" not in log:  # how often a probe compares is not specified
                log.append("eq")
            return False

    namespace = {"__builtins__": Logging({Key(): 0} if p["keyed"] else {})}
    if not p["nameless"]:
        namespace["__name__"] = "replay"
    try:
        exec("class C(base()): pass", namespace)
        ended = []
    except NameError as e:
        tb = e.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        ended = ["NameError"] + ([tb.tb_frame.f_code.co_name] if p["nameless"] else [])
    return " ".join(log + ended)


def keyed(p):
    calls = []

    class Key(str if p["key"] == "str" else object):
        def __hash__(self):
            return hash("len")

        def __eq__(self, other):
            for _ in ():
                pass
            calls.append(other)
            return other == "len"

    def callee(x):
        return len(x)

    def argument(x):
        return type(len).__name__

    def twice(x):
        return abs(len(x) - len(x))

    names = vars(builtins)
    original = names.pop("len")
    names[Key("len") if p["key"] == "str" else Key()] = original
    try:
        value = {"callee": callee, "argument": argument, "twice": twice}[p["where"]]([1, 2])
        seen = list(calls)
    finally:
        del names["len"]
        names["len"] = original
    return "%s %d" % (value, len(seen))


def outcome(p):
    if p["part"] == "keyed":
        return keyed(p)
    if p["part"] == "builder":
        return built(p)
    if p["part"] == "insert":
        namespace = {}
        exec("pass", namespace)
        return repr(namespace["__builtins__"] in (builtins, builtins.__dict__))
    try:
        return lookup(p)
    except (NameError, ImportError) as error:
        return type(error).__name__


check_programs(outcome)
