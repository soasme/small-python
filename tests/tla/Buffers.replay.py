# Replays Buffers.tla: each case exports a buffer from the spec's class B
# and compares the log of __buffer__ and __release_buffer__ calls and the
# result with the model's.
from harness import host
FIELDS = ("program", "outcome")
CASES = ""  # filled in by tests/tla_check.py, with walks() and states()


def export(p, log):
    def __buffer__(self, flags):
        log.extend(["buffer", str(flags)])
        if p["ret"] == "raise":
            raise ValueError
        return memoryview(b"abc") if p["ret"] == "view" else b"abc"
    body = {"__buffer__": __buffer__}
    def __release_buffer__(self, view):
        log.append("release")
        if p["release"] == "fails":
            raise KeyError("release")
    if p["release"] == "unbindable":
        body["__release_buffer__"] = lambda self: log.append("release")
    elif p["release"] != "none":
        body["__release_buffer__"] = __release_buffer__
    B = type("B", (), body)
    how = p["how"]
    if how == "bytes":
        return repr(bytes(B()))
    if how == "bytearray":
        return repr(bytes(bytearray(B())))
    if how == "map":
        return repr(list(map(bytes, [B()]))[0])
    if how == "percent":
        return repr(b"%b" % (B(),))
    m = memoryview(B())
    if how == "with":
        with m:
            data = bytes(m)
    elif how == "release":
        data = bytes(m)
        m.release()
    elif how == "unbound":
        data = bytes(m)
        memoryview.release(m)
    elif how == "collect":
        data = bytes(m)
        ring = [m, B]
        ring.append(ring)
        del m, ring
        host.collect()
    else:
        data = bytes(m)
        del m
    return repr(data)


def resize(p):
    ba = bytearray(b"ab")
    m = memoryview(ba)
    if p["released"]:
        m.release()
    ba.append(1)
    return repr(len(ba))


def reenter(p):
    during = p["during"]

    def release():
        m.release()
        ba.clear()

    class Exporter(bytearray):
        def __hash__(self):
            release()
            return 1

    class Index:
        def __index__(self):
            release()
            return 0

    class Sep(bytes):
        def __len__(self):
            release()
            return 1

    ba = Exporter(b"ab") if during == "hash" else bytearray(b"ab")
    m = memoryview(ba).toreadonly() if during == "hash" else memoryview(ba)
    if during == "index":
        return repr(m[Index()])
    if during == "store":
        m[0] = Index()
        return repr(bytes(ba))
    if during == "hash":
        return repr(hash(m))
    return m.hex(Sep(b":"))


class Key:
    def __init__(self, log): self.log = log
    def __index__(self):
        for _ in (): pass
        self.log.append("index")
        return 1


def index(p, log):
    m = memoryview(bytearray(b"ab"))
    view = p["view"]
    if view == "released": m.release()
    elif view == "readonly": m = m.toreadonly()
    elif view == "zero": m = memoryview(bytearray(b"a")).cast("B", ())
    elif view == "grid": m = m.cast("B", (1, 2))
    if not p["store"]:
        return repr(m[Key(log)])
    m[Key(log)] = 66
    return repr(bytes(m.obj))


class Logged:
    def __init__(self, log, name, value): self.log, self.name, self.value = log, name, value
    def __index__(self):
        for _ in (): pass
        self.log.append(self.name)
        return self.value


def grid(p, log):
    m = memoryview(bytearray(b"abcd")).cast("B", (2, 2))
    key = (Logged(log, "a", 0 if p["first"] == "in" else 5), Logged(log, "b", 1))
    if not p["store"]:
        return repr(m[key])
    m[key] = 66
    return repr(bytes(m.obj))


class Exporter:
    def __init__(self, log, name, data): self.log, self.name, self.data = log, name, data
    def __buffer__(self, flags):
        for _ in (): pass
        self.log.append("get" + self.name)
        return memoryview(self.data)
    def __release_buffer__(self, view):
        for _ in (): pass
        self.log.append("rel" + self.name)


def star(f, *args):
    for _ in (): pass
    return f(*args)


def hashed(p, log):
    class X(bytes):
        def __hash__(self):
            for _ in (): pass
            log.append("hash")
            if p["exporter"] == "raise": raise KeyError
            return 7
    v = memoryview(X(b"ab"))
    ways = {"hash": lambda: hash(v) == hash(b"ab"), "method": lambda: v.__hash__() == hash(b"ab"),
            "passed": lambda: (lambda f: f())(v.__hash__) == hash(b"ab"), "get": lambda: {}.get(v)}
    try:
        return " ".join(repr(ways[p["call"]]()) for _ in range(2))
    except KeyError:
        return "KeyError"


def needle(p, log):
    class N:
        def __index__(self):
            for _ in (): pass
            log.append("index")
            if p["index"] == "raise": raise ValueError
            return "x" if p["index"] == "str" else 98
        def __buffer__(self, flags):
            for _ in (): pass
            log.append("get")
            if p["buffer"] == "raise": raise KeyError
            return memoryview(b"bc")
        def __release_buffer__(self, view):
            log.append("rel")
    try:
        return repr(N() in (bytearray(b"abcd") if p["array"] else b"abcd"))
    except KeyError:
        return "KeyError"


def several(p, log):
    a, b = Exporter(log, "A", b"XY"), Exporter(log, "B", b"Q")
    op = p["op"]
    if op == "replace": return repr(b"zXYz".replace(a, b))
    if op == "join": return repr(b"-".join([a, b]))
    if op == "starred": return repr(star(b"-".join, [a, b]))
    if op == "generator": return repr(b"-".join(x for x in (a, b)))
    if op == "iterator": return repr(b"-".join(iter([a, b])))
    if op == "dict": return repr(b"-".join({a: 1, b: 2}))
    if op == "first": return repr(b"XYz".startswith((a, b)))
    if op == "second": return repr(b"XYz".startswith((b, a)))
    return repr(memoryview(b"XY") == a)


def subclass(p, log):
    class X(bytes if p["base"] == "bytes" else bytearray):
        def __buffer__(self, flags):
            for _ in (): pass
            log.append("get")
            return memoryview(b"BUF")

        def __release_buffer__(self, view):
            for _ in (): pass
            log.append("rel")

    x, use = X(b"own"), p["use"]
    if use == "view":
        with memoryview(x) as m:
            return repr(bytes(m))
    if use == "concat": return repr(b"a" + x)
    if use == "compare": return repr(b"own" == x)
    if use == "decode": return repr(x.decode())
    if use == "from_bytes": return repr(int.from_bytes(x, "big"))
    if use == "super":
        class Y(X.__bases__[0]):
            def __buffer__(self, flags):
                for _ in (): pass
                return super().__buffer__(flags)
        y = Y(b"own")
        data = bytes(y)
        if p["base"] == "bytearray": y.append(33)
        else: y = y + b"!"
        return repr(data) + " " + str(len(y))
    return repr(b"-".join([x, x]))


def item(p, log):
    methods = {"B": "__index__", "d": "__float__", "?": "__bool__"}
    good = {"B": 7, "d": 2.5, "?": True}
    bad = {"B": 256, "d": "x", "?": 1}
    name = methods[p["format"]]

    def convert(self):
        for _ in (): pass
        log.append(name[2:-2])
        return (bad if p["bad"] else good)[p["format"]]
    V = type("V", (), {name: convert})
    m = memoryview(bytearray(8)).cast(p["format"])
    m[0] = V()
    return repr(m[0])


def share(p, log):
    class S:
        def __init__(self): self.inner = memoryview(b"abc")
        def __buffer__(self, flags):
            log.append("get")
            return self.inner
        def __release_buffer__(self, view):
            log.append("rel")
    s = S()
    views = {"view": memoryview(s)}
    m = views["view"]
    views["derived"] = {"slice": lambda: m[1:], "cast": lambda: m.cast("c"), "readonly": m.toreadonly,
                        "view": lambda: memoryview(m)}[p["derive"]]()
    del m
    for name, mark in ((p["first"], "first"), ("derived" if p["first"] == "view" else "view", "last")):
        if p["ends"] == "release":
            views[name].release()
        else:
            del views[name]
        log.append(mark)
    return repr(s.inner[1])


def outcome(p):
    log = []
    try:
        if p["part"] == "export":
            result = export(p, log)
        elif p["part"] == "resize":
            result = resize(p)
        elif p["part"] == "reenter":
            result = reenter(p)
        elif p["part"] == "index":
            result = index(p, log)
        elif p["part"] == "grid":
            result = grid(p, log)
        elif p["part"] == "several":
            result = several(p, log)
        elif p["part"] == "needle":
            result = needle(p, log)
        elif p["part"] == "hash":
            result = hashed(p, log)
        elif p["part"] == "subclass":
            result = subclass(p, log)
        elif p["part"] == "share":
            result = share(p, log)
        elif p["part"] == "item":
            result = item(p, log)
        else:
            result = repr(memoryview(object()))
    except (TypeError, BufferError, ValueError, NotImplementedError, IndexError, KeyError) as error:
        result = type(error).__name__
    return " ".join(log + [result])


check_programs(outcome)
