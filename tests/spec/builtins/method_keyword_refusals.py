# spec: PLS-315 7.4.4, 22.3.1, 22.4.1, 23.1.6, 24.4.2, 28.7, 28.8
# description: A built-in method taking positional parameters only refuses
# keywords before counting its arguments, naming its owner ("str.center()",
# "F.from_number()" on a subclass) or, for a slot wrapper, "wrapper"; its
# counts use the method forms; from_number refuses a value with no numeric
# special method; maketrans checks its later arguments before its first.
from harness import *

class F(float): pass
class Slotted:
    __slots__ = ("a",)
cases = (
    (lambda: "a".capitalize(1, x=1), "str.capitalize() takes no keyword arguments"),
    (lambda: bytearray(b"a").upper(1, x=1), "bytearray.upper() takes no keyword arguments"),
    (lambda: "a".center(x=1), "str.center() takes no keyword arguments"),
    (lambda: b"a".zfill(1, x=1), "bytes.zfill() takes no keyword arguments"),
    (lambda: "a".strip(1, 2), "strip expected at most 1 argument, got 2"),
    (lambda: "a".strip(x=1), "str.strip() takes no keyword arguments"),
    (lambda: "a".partition(), "str.partition() takes exactly one argument (0 given)"),
    (lambda: b"a".removesuffix(1, 2), "bytes.removesuffix() takes exactly one argument (2 given)"),
    (lambda: "a".join(x=1), "str.join() takes no keyword arguments"),
    (lambda: "a".format_map(), "str.format_map() takes exactly one argument (0 given)"),
    (lambda: "a".translate(1, 2), "str.translate() takes exactly one argument (2 given)"),
    (lambda: str.maketrans(), "maketrans expected at least 1 argument, got 0"),
    (lambda: bytearray.maketrans(x=1), "bytearray.maketrans() takes no keyword arguments"),
    (lambda: bytes.maketrans(b"a"), "maketrans expected 2 arguments, got 1"),
    (lambda: F.from_number(), "F.from_number() takes exactly one argument (0 given)"),
    (lambda: F.__getformat__(x=1), "F.__getformat__() takes no keyword arguments"),
    (lambda: list.__class_getitem__(1, 2), "list.__class_getitem__() takes exactly one argument (2 given)"),
    (lambda: type.__dict__.get(), "get expected at least 1 argument, got 0"),
    (lambda: type.__dict__.keys(x=1), "mappingproxy.keys() takes no keyword arguments"),
    (lambda: type.__dict__.__getitem__(1, 2), "expected 1 argument, got 2"),
    (lambda: type.__dict__.__len__(x=1), "wrapper __len__() takes no keyword arguments"),
    (lambda: (1).__setattr__("a", 1, x=1), "wrapper __setattr__() takes no keyword arguments"),
    (lambda: (1).__reduce__(x=1), "object.__reduce__() takes no keyword arguments"),
    (lambda: int.__getstate__(x=1), "unbound method object.__getstate__() needs an argument"),
    (lambda: object.__delattr__(x=1), "descriptor '__delattr__' of 'object' object needs an argument"),
    (lambda: (lambda: 0).__get__(x=1), "wrapper __get__() takes no keyword arguments"),
    (lambda: Slotted.a.__get__(1, 2, 3), "__get__ expected at most 2 arguments, got 3"),
    (lambda: Slotted.a.__get__(), "__get__ expected at least 1 argument, got 0"),
    (lambda: Slotted.a.__set__(1), "__set__ expected 2 arguments, got 1"),
    (lambda: Slotted.a.__get__(Slotted(), x=1), "wrapper __get__() takes no keyword arguments"),
    (lambda: b"a".__buffer__(), "__buffer__ expected 1 argument, got 0"),
    (lambda: memoryview(b"a").__exit__(x=1), "memoryview.__exit__() takes no keyword arguments"),
    (lambda: iter(t"a{1}").__next__(1), "expected 0 arguments, got 1"),
    (lambda: [].sort(1, x=1, key=None), "sort() takes at most 2 arguments (3 given)"),
    (lambda: "a".splitlines(x=1), "splitlines() got an unexpected keyword argument 'x'"),
    (lambda: "a".splitlines(keepends=1, x=1), "splitlines() takes at most 1 keyword argument (2 given)"),
    (lambda: "a".splitlines(1, keepends=1), "splitlines() takes at most 1 argument (2 given)"),
    (lambda: "a".encode("utf-8", None), "encode() argument 'errors' must be str, not None"),
    (lambda: float.from_number(object()), "must be real number, not object"),
    (lambda: float.from_number(1j), "must be real number, not complex"),
    (lambda: complex.from_number([1]), "must be real number, not list"),
    (lambda: str.maketrans(1, 2), "maketrans() argument 2 must be str, not int"),
    (lambda: str.maketrans(1, "a", 3), "maketrans() argument 3 must be str, not int"),
    (lambda: str.maketrans(1, "a"), "first maketrans argument must be a string if there is a second argument"),
)
for call, message in cases:
    assert_eq(str(assert_raises(TypeError, call)), message)

class Half:
    def __float__(self): return 0.5
class Imaginary:
    def __complex__(self): return 2j
assert_eq((float.from_number(Half()), complex.from_number(Imaginary()), type(F.from_number(1))), (0.5, 2j, F))
assert_eq((float.from_number(1.5), float.from_number(True), F.from_number(F(2.5)), complex.from_number(2j), complex.from_number(1.5)),
          (1.5, 1.0, 2.5, 2j, 1.5 + 0j))
assert_eq("a\nb".splitlines(keepends=True), ["a\n", "b"])
view = memoryview(b"a")
assert_eq(view.__exit__(1, 2, 3), None)
assert_raises(ValueError, view.tobytes)
