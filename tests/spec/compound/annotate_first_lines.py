# spec: PLS-315 16.6.1
# description: a compiler-generated annotate function begins at its
# owner's first line: a module's first statement, a class's first
# decorator or class keyword, a function's def keyword after its
# decorators; its code's co_firstlineno is that line, and so is the line
# of the NotImplementedError a format it does not support raises. Inside
# functions as at module level.
from harness import *

source = """

x: int = 1
@deco
class C:

    a: int
    class D:
        @deco
        class E:
            e: int
@deco
def f(
    a: int,
    b: str) -> None: pass
"""

def deco(value): return value

def raised_at(annotate):
    try: annotate(7)
    except NotImplementedError as e: return e.__traceback__.tb_next.tb_lineno
    return None

def lines():
    ns = {"deco": deco}
    exec(source, ns)
    annotates = [ns["__annotate__"], ns["C"].__annotate__, ns["C"].D.E.__annotate__, ns["f"].__annotate__]
    return [(a.__code__.co_firstlineno, raised_at(a)) for a in annotates]

expected = [(3, 3), (4, 4), (9, 9), (13, 13)]

def main():
    return lines()

assert_eq(main(), expected)
assert_eq(lines(), expected)
