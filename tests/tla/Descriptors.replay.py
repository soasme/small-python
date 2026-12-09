# Replays Descriptors.tla: each case builds a descriptor class with the
# spec's methods, binds it, and compares the result and dictionary with
# the model's.
FIELDS = ("program", "outcome")
CASES = ""  # filled in by tests/tla_check.py, with walks() and states()


hashes = []


class Hashed(str):
    def __hash__(self):
        hashes.append(self)
        return str.__hash__(self)


def read(op, a, A, B, label, spelling):
    if op == "get":
        return label(a.x)
    if op == "getattr":
        return label(getattr(a, "x"))
    if op == "getattrd":
        return label(getattr(a, "x", "dflt"))
    if op == "hasattr":
        return repr(hasattr(a, "x"))
    if op in ("classget", "metaget") and spelling == "hashed":
        hashes.clear()
        return label(getattr(A, Hashed("x"))) + {1: " hashed once", 2: " hashed twice"}.get(len(hashes), " hashed %d" % len(hashes))
    if op in ("classget", "metaget"):
        return label(A.x)
    if op == "superget":
        return label(super(A, a).x)
    return label(B.__dict__["x"].__get__(a))


def outcome(p):
    names = {}

    def label(v):
        if type(v) is str and v.startswith("get("):
            return v
        return names.get(id(v), repr(v))

    def __get__(self, instance, owner=None):
        # A loop puts __get__ on the machine, as a pausing read runs it.
        for _ in (): pass
        if p["raises"] != "no":
            raise AttributeError("get")
        return "get(%s, %s)" % (label(instance), label(owner))

    def __set__(self, instance, value):
        return names.setdefault("calls", []).append("set(%s, %r)" % (label(instance), value))

    def __delete__(self, instance):
        return names.setdefault("calls", []).append("delete(%s)" % label(instance))

    body = {}
    methods = p["methods"]
    if "get" in methods:
        body["__get__"] = (staticmethod(__get__) if p["get"] == "static" else
                           type("G", (), {"__call__": lambda g, d, instance, owner=None: __get__(d, instance, owner)})()
                           if p["get"] == "callable" else __get__)
    if "set" in methods:
        body["__set__"] = __set__
    if "delete" in methods:
        body["__delete__"] = __delete__
    D = type("D", (), body)
    d = D()
    meta = type("M", (type,), {"x": d}) if p["op"] == "metaget" else type
    body = {} if meta is not type else {"x": d}
    if p["raises"] == "fallback":
        # A loop puts __getattr__ on the machine too.
        def __getattr__(self, name):
            for _ in (): pass
            return "fallback"
        body["__getattr__"] = __getattr__
    B = meta("B", (list,) if p["base"] == "list" else (), body)
    A = meta("A", (B,), {"x": 999} if p["op"] == "superget" else {"x": "cls"} if meta is not type and p["dict"] else {})
    a = A()
    names.update({id(a): "a", id(A): "A", id(meta): "M", id(None): "None", id(d): "D"})
    if p["dict"]:
        a.__dict__["x"] = "inst"
    op = p["op"]
    try:
        if op in ("get", "getattr", "getattrd", "hasattr", "classget", "superget", "direct", "metaget"):
            return read(op, a, A, B, label, p["spelling"])
    except AttributeError as e:
        return "AttributeError x" if p["raises"] == "yes" and e.name == "x" else "AttributeError"
    try:
        if op == "classset":
            A.x = 1
            return "None " + repr(A.__dict__["x"])
        if op == "set":
            a.x = 1
        elif op == "objset":
            object.__setattr__(a, "x", 1)
        elif op == "objdel":
            object.__delattr__(a, "x")
        else:
            del a.x
        result = " ".join(names.get("calls", [])) or "None"
    except AttributeError:
        result = "AttributeError"
    return result + " " + repr(a.__dict__)


check_programs(outcome)
