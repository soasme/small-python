# spec: PLS-315 9.3.1, 9.7, 27.2, 28.2
# description: Compiled names survive later definitions, replaced signatures,
# private-name rewriting and collection while their code remains reachable.
from harness import *

names = tuple("p" + str(i) for i in range(33))
source = "def read(" + ", ".join(names) + "):\n"
source += "    return (" + ", ".join(names) + ")\n"
source += "\n".join("unused" + str(i) + " = " + str(i) for i in range(65))
namespace = {}
code = compile(source, "<name-storage>", "exec")
exec(code, namespace)
read = namespace.pop("read")
replacement = read.__code__.replace(co_varnames=tuple("q" + str(i) for i in range(33)))
renamed = type(read)(replacement, {}, "renamed")
del source, code, namespace, replacement
host.collect()
values = tuple(range(33))
assert read(*values) == values
assert renamed(**{"q" + str(i): i for i in range(33)}) == values
assert read(**dict(zip(names, values))) == values
del read
host.collect()
assert renamed(*values) == values
assert_raises(TypeError, lambda: renamed(p0=0))

# Parameter and attribute names are mangled, but keyword spelling is not.
# The compiler must keep both spellings independently through code release.
namespace = {}
exec("""
class Private:
    __value = 41
    def read(self, __argument):
        return self.__value, __argument
    def forward(self, callback):
        return callback(__argument=self.__value)
""", namespace)
instance = namespace.pop("Private")()
del namespace
host.collect()
assert instance.read(_Private__argument=43) == (41, 43)
assert instance.forward(lambda **kw: kw) == {"__argument": 41}
assert_raises(TypeError, lambda: instance.read(__argument=43))

# A suspended body retains names from both ends of a large definition.
namespace = {}
source = "def generate():\n"
source += "".join("    value" + str(i) + " = " + str(i) + "\n" for i in range(33))
source += "    yield value0\n    yield value32\n"
exec(source, namespace)
generator = namespace.pop("generate")()
del source, namespace
assert next(generator) == 0
host.collect()
assert next(generator) == 32
generator.close()
