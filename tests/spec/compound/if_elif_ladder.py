# spec: PLS-315 15.1, 18.2.3
# description: An if statement's elif clauses are not nested blocks: a
# ladder of hundreds of them, each body nested a few blocks deeper,
# compiles and takes the first clause whose test is true.
from harness import *

def ladder(count, depth):
    lines = ["def pick(x):", "    if x == -1:", "        return -1"]
    for i in range(count):
        lines.append("    elif x == %d:" % i)
        indent = "        "
        for level in range(depth):
            lines.append(indent + "if x >= 0:")
            indent += "    "
        lines.append(indent + "return %d" % i)
    lines.append("    else:")
    lines.append("        return None")
    namespace = {}
    exec("\n".join(lines) + "\n", namespace)
    return namespace["pick"]

pick = ladder(300, 3)
assert pick(-1) == -1
assert pick(0) == 0
assert pick(127) == 127
assert pick(128) == 128
assert pick(299) == 299
assert pick(300) is None

pick = ladder(1000, 0)
assert pick(999) == 999
