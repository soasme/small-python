# spec: PLS-315 20.1.4, 23.7.2, 29.4, 29.5
# description: object.__reduce_ex__ treats the intrinsic classes of union
# types and of P.args and P.kwargs as classes of this Standard: below
# protocol 2 ReduceBase is the class itself ("cannot pickle 'Union'
# object"), from protocol 2 DefaultState refuses them with their tname.
# An Interpolation reduces to its class and its four attributes; a template
# string iterator cannot be pickled.
from harness import *

def f[**P](): pass
P, = f.__type_params__
for value, name, tname in ((int | str, "Union", "typing.Union"), (P.args, "ParamSpecArgs", "typing.ParamSpecArgs"),
                           (P.kwargs, "ParamSpecKwargs", "typing.ParamSpecKwargs")):
    for call, message in ((lambda: value.__reduce__(), f"cannot pickle '{name}' object"),
                          (lambda: value.__reduce_ex__(1), f"cannot pickle '{name}' object"),
                          (lambda: value.__reduce_ex__(2), f"cannot pickle '{tname}' object"),
                          (lambda: value.__reduce_ex__(5), f"cannot pickle '{tname}' object")):
        e = assert_raises(TypeError, call)
        assert_eq(str(e), message)

x = 1
item = t"{x!r:>{4}}".interpolations[0]
Interpolation = type(item)
assert_eq(item.__reduce__(), (Interpolation, (1, "x", "r", ">4")))
assert_eq(item.__reduce_ex__(2), (Interpolation, (1, "x", "r", ">4")))
assert_eq(t"{x}".interpolations[0].__reduce__(), (Interpolation, (1, "x", None, "")))
rebuild, arguments = item.__reduce__()
copy = rebuild(*arguments)
assert_eq((copy.value, copy.expression, copy.conversion, copy.format_spec), (1, "x", "r", ">4"))
assert_eq(str(assert_raises(TypeError, Interpolation.__reduce__)), "unbound method Interpolation.__reduce__() needs an argument")
assert_eq(str(assert_raises(TypeError, Interpolation.__reduce__, 1)),
          "descriptor '__reduce__' for 'string.templatelib.Interpolation' objects doesn't apply to a 'int' object")
assert_eq(str(assert_raises(TypeError, item.__reduce__, 1)), "Interpolation.__reduce__() takes no arguments (1 given)")

iterator = iter(t"a{x}")
e = assert_raises(TypeError, iterator.__reduce_ex__, 2)
assert_eq(str(e), "cannot pickle 'string.templatelib.TemplateIter' object")
