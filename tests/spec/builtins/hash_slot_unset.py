# spec: PLS-315 7.5.7, 7.3.2, 26.1
# description: A __slots__ member named __hash__ is a descriptor whose read
# of an instance that has no value for it raises AttributeError, which
# LookupSpecialMaybe takes as no __hash__: hash(), a dict, a set and a tuple
# holding the instance name it unhashable; once the slot holds a callable,
# hash() calls it. Inside functions as at module level.
from harness import *

class K:
    __slots__ = ('__hash__',)

def attempt(f):
    try: return f()
    except Exception as e: return type(e).__name__, str(e)

def hashes():
    k = K()
    out = [attempt(lambda: hash(k)), attempt(lambda: {k: 1}), attempt(lambda: {k}),
           attempt(lambda: k in {1: 2}), attempt(lambda: hash((k,)))]
    k.__hash__ = lambda: 5
    out.append(hash(k))
    return out

expected = [("TypeError", "unhashable type: 'K'"), ("TypeError", "cannot use 'K' as a dict key (unhashable type: 'K')"),
            ("TypeError", "cannot use 'K' as a set element (unhashable type: 'K')"),
            ("TypeError", "cannot use 'K' as a dict key (unhashable type: 'K')"), ("TypeError", "unhashable type: 'K'"), 5]

def main():
    return hashes()

assert_eq(main(), expected)
assert_eq(hashes(), expected)
