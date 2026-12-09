# Replays BuiltinsNumeric.tla: each case runs the spec's source in a fresh
# namespace and compares the repr of its result (or the exception and its
# message, a SyntaxError's without the location) with the model's.
FIELDS = ("program", "outcome")
CASES = ""  # filled in by tests/tla_check.py, with walks() and states()
class R:
    def __round__(self, n=None): return ("round", n)
    def __abs__(self): return "abs"
class I:
    def __index__(self): return 10
class J:
    calls = 0
    def __index__(self):
        for _ in ():  # a loop: __index__ runs on the machine
            pass
        J.calls += 1
        return 65
class Int(int): pass
class Shown(str):
    def __repr__(self):
        for _ in (): pass
        return "shown"
class IndexedText(str):
    def __index__(self): return 7
class ShownArray(bytearray):
    def __repr__(self): return "array"
class F(float): pass
class Z:
    def __radd__(self, other): return 0.0
class A:
    def __add__(self, other): return ("add", other)
    def __radd__(self, other): return ("radd", other)
class D:
    def __divmod__(self, other): return "divmod"
    def __rpow__(self, other): return "rpow"
AS = [-25, -15, -7, -1, 0, 3, 8, 25, 35]
BS = [-3, -1, 0, 2, 5]
OPS = ["divmod", "pow", "pow_mod", "pow_mod_by", "round", "abs", "bin", "oct", "hex", "minmax", "sum"]


def numeric(op, a, b):
    try:
        if op == "divmod": return repr(divmod(a, b))
        if op == "pow": return repr(pow(a, b)) if b >= 0 else repr(type(pow(a, b)).__name__)
        if op == "pow_mod": return repr(pow(a, b, 7))
        if op == "pow_mod_by": return repr(pow(a, 2, b))
        if op == "round": return repr(round(a, b))
        if op == "abs": return repr(abs(a))
        if op == "bin": return repr(bin(a))
        if op == "oct": return repr(oct(a))
        if op == "hex": return repr(hex(a))
        if op == "minmax": return repr((min(a, b), max(a, b), min([b, a], key=abs), max((), default=a)))
        if op == "sum": return repr(sum([a, b], 10))
    except (ValueError, ZeroDivisionError) as error:
        return "%s: %s" % (type(error).__name__, error)

SOURCES = {
    "round_half_even": 'result = (round(0.5), round(1.5), round(2.5), round(-0.5), round(-1.5))',
    "round_float_digits": 'result = (round(2.675, 2), round(1234.5, -2), round(0.125, 2), type(round(1.5, 0)).__name__)',
    "round_none": 'result = (round(3.7, None), type(round(3.7, None)).__name__, round(5, None))',
    "round_keyword_calls": "log = []\nclass D:\n    def __init__(s, n): s.n = n\n    def __index__(s):\n        for _ in (): pass\n        log.append(s.n)\n        return s.n\n"
                           "result = (round(2.25, ndigits=D(1)), round(ndigits=D(-1), number=15), log)",
    "round_hook": 'result = (round(R()), round(R(), 2))',
    "round_no_hook": 'result = round(object())',
    "round_inf": "result = round(float('inf'))",
    "round_nan": "result = round(float('nan'))",
    "round_bad_ndigits": 'result = round(1.5, 1.0)',
    "abs_hook": 'result = (abs(R()), abs(-2.5), abs(3 + 4j), abs(True), abs(-0.0))',
    "abs_bad": "result = abs('x')",
    "divmod_float": 'result = (divmod(7.5, 2), divmod(-7.5, 2), divmod(7, -2.0))',
    "divmod_hook": 'result = (divmod(D(), 1), pow(2, D()))',
    "divmod_complex": 'result = divmod(1j, 1)',
    "divmod_zero_float": 'result = divmod(1.0, 0)',
    "pow_float": 'result = (pow(2, 0.5), pow(4, -1), pow(2.0, 3), pow(-8, 1/3).real > 0)',
    "pow_mod_float": 'result = pow(2.0, 3, 5)',
    "pow_keywords": 'result = pow(base=2, exp=10, mod=1000)',
    "pow_zero_zero": 'result = (pow(0, 0), pow(0.0, 0.0), 0 ** 0)',
    "sum_floats": 'result = (sum([0.1] * 10), sum([0.1] * 10) == 1.0, sum([1e100, 1.0, -1e100]))',
    "sum_compensated": 'result = (sum([1e100, 1, -1e100]), sum([1e100, True, -1e100]), sum([1e100j, 1j, -1e100j]), sum([1e100 + 0j, 1, -1e100]))',
    "sum_stages": 'result = (sum([Int(1), 1e100, 1.0, -1e100]), sum([1e100, F(1.0), 1.0, -1e100]), sum([1, Z(), 1e100, 1.0, -1e100]), sum([1e100, 1j, 1.0, -1e100]), sum([1e100, 1.0, -1e100], True))',
    "sum_add": 'result = sum([A()]) + sum([0.5], A())',
    "sum_strings": "result = sum(['a', 'b'], '')",
    "sum_bytes": "result = sum([b'a'], b'')",
    "sum_start_kw": 'result = (sum([1, 2], start=10), sum([[1], [2]], []))',
    "sum_empty": 'result = (sum([]), sum((), 5), type(sum([], 0.0)).__name__)',
    "minmax_python_iter": "log = []\nclass It:\n    def __init__(self, n): self.n = n\n    def __iter__(self):\n        for _ in (): pass\n        log.append('iter')\n        return iter(range(self.n))\n"
                          "def key(v):\n    for _ in (): pass\n    log.append(v)\n    return -v\n"
                          "result = (min(It(3), key=key), max(It(0), key=key, default=7), log)",
    "min_key_default": "result = (min([3, 1, 2], key=lambda x: -x), min([], default='d'), max('abc'), max(1, 2, 3, key=str))",
    "min_empty": 'result = min([])',
    "max_empty": 'result = max(())',
    "min_default_with_many": 'result = min(1, 2, default=0)',
    "min_no_args": 'result = min()',
    "min_first_of_equal": "result = (min([(1, 'a'), (1, 'b')], key=lambda t: t[0]), max([(1, 'a'), (1, 'b')], key=lambda t: t[0]))",
    "max_mixed": "result = max(1, 'a')",
    "max_reflected_declined": "log = []\nclass D:\n    def __lt__(self, o): log.append('lt'); return NotImplemented\n"
                              "try: max([D(), 5])\nexcept TypeError as e: result = (str(e), log)",
    "minmax_sources": "log = []\nclass V:\n    def __init__(self, n): self.n = n\n    def __gt__(self, o): log.append(('>', self.n, o.n)); return self.n > o.n\n    def __lt__(self, o): log.append(('<', self.n, o.n)); return self.n < o.n\nclass It:\n    def __iter__(self): log.append('iter'); return iter([V(2), V(5), V(1)])\ndef gen(*xs):\n    for x in xs: log.append('g'); yield V(x)\nresult = (max(gen(1, 3, 2)).n, min(It()).n, max(map(V, [4, 9])).n, log)",
    "bin_index": 'result = (bin(I()), oct(I()), hex(I()), hex(-255))',
    "int_index_calls": 'class K:\n    calls = 0\n    def __index__(self):\n        for _ in (): pass\n        K.calls += 1\n        return 65\n'
                       'result = (int(K()), float(K()), K.calls)',
    "index_calls": 'result = (bin(J()), oct(J()), hex(J()), chr(J()), J.calls)',
    "round_index_calls": 'class D:\n    def __init__(self, n): self.n = n\n    def __index__(self):\n        for _ in (): pass\n        return self.n\n'
                         'result = (round(2.25, D(1)), round(1250, D(-2)), round(5, D(True)), round(0.5, D(0)))',
    "round_index_bad": 'class D:\n    def __init__(self, n): self.n = n\n    def __index__(self):\n        for _ in (): pass\n        return self.n\nresult = round(1.5, D("x"))',
    "bin_float": 'result = bin(3.0)',
    "hex_float_method": 'result = (1.5).hex()',
    "complex_forms": "result = (complex(), complex(1), complex(1, 2), complex('1+2j'), complex(' 3j '), complex(1j, 1j))",
    "complex_bad_string": "result = complex('1 + 2j')",
    "complex_string_second": "result = complex('1', 2)",
    "float_forms": "result = (float(), float(' -1.5e3 '), float('-inf'), repr(float('nan')), float('1_0.5'), float(True))",
    "float_bad": "result = float('1__0')",
    "text_index": "result = (int(IndexedText('x')), float(IndexedText('1.5')))",
    "text_repr": "def rejected(f):\n    try: f()\n    except ValueError as e: return str(e)\n"
                 "result = [rejected(f) for f in (lambda: float(Shown('x')), lambda: int(Shown('x'), 16), lambda: float(ShownArray(b'x')), lambda: int(ShownArray(b'x')))]",
    "int_forms": "result = (int(), int(3.9), int(-3.9), int('0x1f', 16), int('0x1f', 0), int(' 0b101 ', 0), int('z', 36), int(True))",
    "complex_fallbacks": "log = []\n"
                         "class F:\n"
                         "    def __float__(self):\n"
                         "        for _ in (): pass\n"
                         "        log.append('float')\n"
                         "        return 1.5\n"
                         "class I:\n"
                         "    def __index__(self):\n"
                         "        for _ in (): pass\n"
                         "        log.append('index')\n"
                         "        return 2\n"
                         "class N: pass\n"
                         "def bad(*a):\n"
                         "    try: complex(*a)\n"
                         "    except TypeError as e: return str(e)\n"
                         "result = (complex(F()), complex(I()), bad(F(), N()), bad(F(), '1'), complex(I(), F()), log)",
    "int_from_bytes": 'log = []\n'
                      'class B:\n'
                      '    def __bytes__(self):\n'
                      '        for _ in range(2): pass\n'
                      "        log.append('bytes')\n"
                      "        return b'\\x01\\x00'\n"
                      'class Made(int):\n'
                      '    def __new__(cls, v):\n'
                      '        for _ in range(2): pass\n'
                      "        log.append('new')\n"
                      '        return int.__new__(cls, v)\n'
                      "result = (int.from_bytes(B()), int.from_bytes(B(), 'little', signed=True), Made.from_bytes(B()), type(Made.from_bytes(B())).__name__, log)",
    "complex_from_number": "log = []\n"
                           "class F:\n"
                           "    def __float__(self):\n"
                           "        for _ in range(2): pass\n"
                           "        log.append('float')\n"
                           "        return 0.5\n"
                           "class Made(complex):\n"
                           "    def __new__(cls, v):\n"
                           "        for _ in range(2): pass\n"
                           "        log.append('new')\n"
                           "        return complex.__new__(cls, v)\n"
                           "result = (complex.from_number(F()), Made.from_number(F()), type(Made.from_number(1j)).__name__, log)",
    "complex_parts": "log = []\n"
                     "class C:\n"
                     "    def __complex__(self):\n"
                     "        for _ in range(2): pass\n"
                     "        log.append('complex')\n"
                     "        return 1+2j\n"
                     "    def __float__(self):\n"
                     "        for _ in range(2): pass\n"
                     "        log.append('float')\n"
                     "        return 3.0\n"
                     "def g():\n"
                     "    yield complex(C(), C())\n"
                     "    yield complex(imag=C(), real=C())\n"
                     "result = (list(g()), log)",
    "int_base_first": "log = []\nclass B:\n    def __index__(self):\n        log.append(2)\n        return 2\n"
                      "def bad(*a):\n    try: return int(*a)\n    except (TypeError, ValueError) as e: return type(e).__name__\n"
                      "result = (int('100', B()), bad(5, B()), bad(5, 99), len(log) + int('1', B()))",
    "int_bad_base": "result = int('10', 1)",
    "int_too_many": "def m(f):\n    try: f()\n    except TypeError as e: return str(e)\nresult = (m(lambda: int(1, 2, 3, x=1)), m(lambda: str.__new__(str, 1, 2, 3, 4, x=1)))",
    "int_leading_zero": "result = int('010', 0)",
    "int_float_inf": "result = int(float('inf'))",
    "int_float_nan": "result = int(float('nan'))",
    "bool_forms": "result = (bool(), bool(0j), bool([0]), bool(''), bool(' '))",
    "bool_kw": 'result = bool(x=1)'
}


TYPES = {name: value for name, value in list(globals().items()) if isinstance(value, type) and name[0].isupper()}


def generated(p):
    return numeric(p["op"], p["a"], p["b"])


def run(p):
    if "case" not in p:
        return generated(p)
    namespace = dict(TYPES)
    try:
        exec(compile(SOURCES[p["case"]], "<case>", "exec"), namespace)
        return repr(namespace.get("result"))
    except SyntaxError as error:
        return "%s: %s" % (type(error).__name__, error.msg)
    except Exception as error:
        return "%s: %s" % (type(error).__name__, error)


def outcome(p):
    # TLA+ strings are ASCII.
    return run(p).encode("ascii", "backslashreplace").decode()


check_programs(outcome)
