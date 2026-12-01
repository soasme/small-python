# spec: PLS-315 14.3, 29.5.1
# description: An augmented |= of classes, None and sentinels has no in-place
# method and makes the union as | does, to a name, an attribute and an item,
# inside functions as at module level; an operand that is no union member
# raises the augmented TypeError.
from harness import *

class Box: pass

def unions():
    a = int
    a |= str
    b = None
    b |= int
    box = Box(); box.t = int
    box.t |= None
    d = {'k': bytes}
    d['k'] |= a
    try:
        e = int
        e |= 1
        bad = None
    except TypeError as error:
        bad = str(error)
    return [repr(a), repr(b), repr(box.t), repr(d['k']), bad]

expected = ['int | str', 'None | int', 'int | None', 'bytes | int | str',
            "unsupported operand type(s) for |=: 'type' and 'int'"]
assert_eq(unions(), expected)
a = int
a |= str
assert_eq(repr(a), 'int | str')
