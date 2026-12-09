# spec: PLS-315 15.4.3, 15.5.2, 16.1.1, 13.14, 16.7
# description: where four early errors are reported: a bare except before
# another handler spans that handler; async with and async for outside an
# async function span the statement; a lambda's bare * before ** or its
# colon is reported at the token after its comma; a type parameter without
# a default after one with a default spans that parameter.
from harness import *

def span(source):
    error = assert_syntax_error(source)
    return error.msg, error.lineno, error.offset, error.end_lineno, error.end_offset

bare = "default 'except:' must be last"
assert_eq(span("try:\n pass\nexcept:\n x = 1\n y = 2\nexcept A:\n pass"), (bare, 3, 1, 5, 7))
assert_eq(span("try:\n pass\nexcept: pass\nexcept A: pass"), (bare, 3, 1, 3, 13))
assert_eq(span("try:\n pass\nexcept:\n pass\n# c\nexcept A:\n pass"), (bare, 3, 1, 4, 6))
assert_eq(span("async with a: pass"), ("'async with' outside async function", 1, 1, 1, 19))
assert_eq(span("def f():\n async for x in y:\n  pass\n else:\n  z = 1\nq = 2"), ("'async for' outside async function", 2, 2, 5, 8))
star = "named parameters must follow bare *"
assert_eq(span("lambda a, *, **k: 0"), (star, 1, 14, 1, 16))
assert_eq(span("lambda *, : 0"), (star, 1, 11, 1, 12))
assert_eq(span("lambda *: 0"), (star, 1, 9, 1, 10))
follows = "non-default type parameter '%s' follows default type parameter"
assert_eq(span("def f[T = int, U: str](): pass"), (follows % "U", 1, 16, 1, 22))
assert_eq(span("def f[T = int, *Ts](): pass"), (follows % "Ts", 1, 16, 1, 19))
assert_eq(span("type X[T = int, U] = 1"), (follows % "U", 1, 17, 1, 18))
