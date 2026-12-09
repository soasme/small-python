# spec: PLS-315 24.4.1, 24.4.2
# description: views derived from a view of an object with a Python
# __buffer__ (slices, casts, toreadonly, memoryview of the view) share its
# export: __release_buffer__ runs once, when the last of them is released
# or dies, after the export on the view __buffer__ returned has ended; that
# view is not released and can be released by __release_buffer__. Each
# memoryview(o) is a separate export, even of one returned view.
from harness import *

log = []

class Exporter:
    def __init__(self): self.inner = memoryview(b"abc")
    def __buffer__(self, flags):
        log.append("get")
        return self.inner
    def __release_buffer__(self, view):
        log.append("rel %s" % (view is self.inner))

def check(label, run, expected):
    log.clear()
    run()
    assert_eq(log, expected, label)

x = Exporter()

def slices():
    m = memoryview(x); s = m[1:]; c = m.cast("c"); r = m.toreadonly(); v = memoryview(m)
    for view in (m, s, c, r):
        view.release()
        log.append("released")
    assert_eq(v[0], 97, "a derived view reads after the others are released")
    v.release()
check("release of each derived view", slices, ["get", "released", "released", "released", "released", "rel True"])

def deaths():
    m = memoryview(x); s = m[1:]
    del m
    log.append("deleted m")
    del s
    log.append("deleted s")
check("death of the last view", deaths, ["get", "deleted m", "rel True", "deleted s"])

def exported():
    m = memoryview(x)
    try:
        x.inner.release()
    except BufferError as e:
        log.append(str(e))
    m.release()
    x.inner.release()
    log.append("inner released")
    x.inner = memoryview(b"abc")
check("the returned view holds an export until the last view ends", exported,
      ["get", "memoryview has 1 exported buffer", "rel True", "inner released"])

def twice():
    a = memoryview(x); b = memoryview(x)
    a.release()
    log.append("a")
    b.release()
    log.append("b")
check("each memoryview(o) is its own export", twice, ["get", "get", "rel True", "a", "rel True", "b"])

class Releasing(Exporter):
    def __release_buffer__(self, view):
        obj = view.obj
        view.release()
        log.append("inner released %s" % obj)

y = Releasing()
def releasing():
    with memoryview(y) as m:
        log.append(bytes(m[1:]))
check("__release_buffer__ may release the returned view", releasing, ["get", b"bc", "inner released b'abc'"])

class Chained:
    def __buffer__(self, flags): return memoryview(x)
    def __release_buffer__(self, view): log.append("chained")

def chained():
    m = memoryview(Chained()); c = m.cast("B")
    m.release()
    log.append("m")
    c.release()
    log.append("c")
check("a returned view ends when its exporter's last view ends", chained, ["get", "m", "chained", "rel True", "c"])
print("ok")
