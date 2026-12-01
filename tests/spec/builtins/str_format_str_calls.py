# spec: PLS-315 23.4, 7.5.8
# description: str.format of an object whose __format__ is object's formats
# an empty spec, also a nested spec that comes out empty, as str() of it:
# its Python __str__, else its __repr__, each called once in field order,
# which may loop or raise; a non-empty spec raises TypeError. Inside
# functions as at module level.
from harness import *
log = []
class S:
    def __init__(self, tag): self.tag = tag
    def __str__(self):
        for i in range(50): pass
        log.append(self.tag); return 's' + self.tag
class R:
    def __repr__(self): log.append('r'); return 'r'
class Bad:
    def __str__(self): raise ValueError('bad str')

def failure(f):
    try: return f()
    except Exception as e: return type(e).__name__, str(e)

def results():
    log.clear()
    out = ['{} {}|{}'.format(S('a'), R(), S('b')), '{0}{0:}{x}'.format(S('c'), x=R()), '{0:{1}}'.format(S('d'), ''),
           '{a.tag}{a}'.format(a=S('e')), '{:}'.format(R()), failure(lambda: '{}'.format(Bad())),
           failure(lambda: '{:x}'.format(S('f')))]
    return out + [list(log)]

expected = ['sa r|sb', 'scscr', 'sd', 'ese', 'r', ('ValueError', 'bad str'),
            ('TypeError', 'unsupported format string passed to S.__format__'),
            ['a', 'r', 'b', 'c', 'c', 'r', 'd', 'e', 'r']]
assert_eq(results(), expected)
log.clear()
assert_eq('{}{}'.format(S('m'), R()), 'smr')
assert_eq(log, ['m', 'r'])
