# spec: PLS-315 10.4.2, 28.8
# description: type's descriptors for __name__, __bases__, __base__, __mro__,
# __dict__, __annotations__, __doc__, __type_params__,
# __text_signature__, __module__ and __abstractmethods__, called directly,
# read the class's own namespace as 10.4.2 states, whatever its metaclass
# defines under those names; an absent __module__ or __abstractmethods__
# raises AttributeError naming the attribute (a class made where globals
# have no __name__ has no __module__).
from harness import *

class M(type):
    __doc__ = property(lambda k: "meta doc")
    __type_params__ = property(lambda k: ("meta",))
    __text_signature__ = property(lambda k: "meta sig")
    __module__ = property(lambda k: "meta mod")
    __abstractmethods__ = property(lambda k: "meta abstract")
    __name__ = property(lambda k: "meta name")
    __bases__ = __base__ = __mro__ = __dict__ = __annotations__ = property(lambda k: "meta")

class K(metaclass=M):
    "K(a, b)\n--\n\nown doc"

class D:
    __doc__ = property(lambda self: "instance doc")

def read(name, cls):
    try: return type.__dict__[name].__get__(cls)
    except AttributeError as e: return "AttributeError", str(e)

assert_eq([read(name, K) for name in ("__doc__", "__type_params__", "__text_signature__", "__abstractmethods__")],
          ["K(a, b)\n--\n\nown doc", (), "(a, b)", ("AttributeError", "__abstractmethods__")])
assert_eq(read("__module__", K), __name__)
assert_eq((read("__name__", K), K.__name__), ("K", "meta name"))
assert_eq((read("__bases__", K), read("__base__", K), read("__mro__", K), read("__annotations__", K), type(read("__dict__", K)).__name__),
          ((object,), object, (K, object), {}, "mappingproxy"))
assert_eq((K.__bases__, K.__base__, K.__mro__, K.__dict__, K.__annotations__), ("meta",) * 5)
class L(metaclass=M):
    x: int
assert_eq((read("__annotations__", L), read("__annotations__", L), L.__annotations__), ({"x": int}, {"x": int}, "meta"))
assert_eq((K.__doc__, K.__type_params__, K.__text_signature__, K.__module__, K.__abstractmethods__),
          ("meta doc", ("meta",), "meta sig", "meta mod", "meta abstract"))
namespace = {"M": M}
exec("N = M('N', (), {})", namespace)
N = namespace["N"]
assert_eq((read("__module__", N), N.__module__), (("AttributeError", "__module__"), "meta mod"))
assert_true(isinstance(read("__doc__", D), property))
class G[T]: pass
assert_eq((read("__type_params__", G)[0].__name__, read("__doc__", G), read("__abstractmethods__", G)),
          ("T", None, ("AttributeError", "__abstractmethods__")))
assert_eq((read("__doc__", int), read("__module__", int), read("__type_params__", int)), (int.__doc__, "builtins", ()))
