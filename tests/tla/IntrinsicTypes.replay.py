# Replays IntrinsicTypes.tla: each case runs the spec's source in a fresh
# namespace and compares the repr of its result (or the exception and its
# message, a SyntaxError's without the location) with the model's.
FIELDS = ("program", "outcome")
CASES = ""  # filled in by tests/tla_check.py, with walks() and states()
from harness import host


class types:
    """The types facade's names, bound by the Core expressions of PLS-315
    Annex C.1, so that a sample's type is compared with an intrinsic
    obtained another way."""
    def _f(): pass
    def _g(): yield
    async def _c(): pass
    async def _ag(): yield
    class _C:
        __slots__ = ("a",)
        def f(self): pass
    def _frame():
        try:
            raise ValueError
        except ValueError as e:
            return e.__traceback__
    FunctionType = LambdaType = type(lambda: None)
    CodeType = type((lambda: None).__code__)
    CellType = type((lambda x: lambda: x)(0).__closure__[0])
    MethodType = type(_C().f)
    BuiltinFunctionType = BuiltinMethodType = type(len)
    WrapperDescriptorType = type(object.__init__)
    MethodWrapperType = type(object().__str__)
    MethodDescriptorType = type(str.join)
    ClassMethodDescriptorType = type(dict.__dict__["fromkeys"])
    GetSetDescriptorType = type(int.__dict__["real"])
    MemberDescriptorType = type(_C.a)
    MappingProxyType = type(type.__dict__)
    ModuleType = type(__import__("builtins"))
    GeneratorType = type(_g())
    _coroutine = _c()
    CoroutineType = type(_coroutine)
    _coroutine.close()
    AsyncGeneratorType = type(_ag())
    TracebackType = type(_frame())
    FrameType = type(_frame().tb_frame)
    FrameLocalsProxyType = type(_frame().tb_frame.f_locals)
    GenericAlias = type(list[int])
    UnionType = type(int | str)
    NoneType, EllipsisType, NotImplementedType = type(None), type(...), type(NotImplemented)


def _f(): pass
def _g(): yield
async def _c(): pass
async def _ag(): yield
class _S:
    __slots__ = ("a",)
    def m(self): pass
def _cell():
    v = 1
    return (lambda: v).__closure__[0]
try:
    raise ValueError
except ValueError as _e:
    _tb = _e.__traceback__

SAMPLES = {
    "FunctionType": lambda: _f, "LambdaType": lambda: (lambda: 0), "GeneratorType": lambda: _g(),
    "CoroutineType": lambda: _c(), "AsyncGeneratorType": lambda: _ag(), "CodeType": lambda: _f.__code__,
    "CellType": _cell, "MethodType": lambda: _S().m, "BuiltinFunctionType": lambda: len,
    "BuiltinMethodType": lambda: [].append, "WrapperDescriptorType": lambda: object.__init__,
    "MethodWrapperType": lambda: object().__str__, "NotImplementedType": lambda: NotImplemented,
    "MethodDescriptorType": lambda: str.join, "ClassMethodDescriptorType": lambda: dict.__dict__["fromkeys"],
    "ModuleType": lambda: __import__("builtins"), "TracebackType": lambda: _tb, "FrameType": lambda: host.frame(),
    "GetSetDescriptorType": lambda: int.__dict__["real"], "MemberDescriptorType": lambda: _S.a,
    "MappingProxyType": lambda: type.__dict__ if False else _S.__dict__, "EllipsisType": lambda: ...,
    "NoneType": lambda: None, "GenericAlias": lambda: list[int], "UnionType": lambda: int | str,
    "FrameLocalsProxyType": lambda: host.frame().f_locals,
}


def intrinsic(name):
    sample = SAMPLES[name]()
    kind = type(sample)
    result = (kind.__name__, getattr(types, name) is kind, kind.__module__, isinstance(sample, getattr(types, name)))
    if name in ("CoroutineType",): sample.close()
    return repr(result)

SOURCES = {
    "method_ctor": 'class A: pass\ndef f(self, x): return (self, x)\na = A()\nm = types.MethodType(f, a)\nresult = (m.__self__ is a, m.__func__ is f, m(1)[1])',
    "method_not_callable": 'types.MethodType(1, 2)',
    "module_ctor": "m = types.ModuleType('m', 'doc')\nm.x = 1\nresult = (m.__name__, m.__doc__, m.x, repr(m))",
    "module_bad_name": 'types.ModuleType(1)',
    "cell_empty": 'types.CellType().cell_contents',
    "cell_set": 'c = types.CellType(1)\nc.cell_contents = 2\nresult = c.cell_contents',
    "cell_shared": 'def f():\n    v = 1\n    def g(): return v\n    g.__closure__[0].cell_contents = 5\n    return v\nresult = f()',
    "proxy_readonly": "p = types.MappingProxyType({'a': 1})\np['a'] = 2",
    "proxy_live": "d = {'a': 1}\np = types.MappingProxyType(d)\nd['b'] = 2\nresult = (len(p), p['b'], 'b' in p, p.get('c', 0))",
    "proxy_bad": 'types.MappingProxyType([1])',
    "proxy_or": "result = types.MappingProxyType({'a': 1}) | {'b': 2}",
    "proxy_copy": "c = types.MappingProxyType({'a': 1}).copy()\nresult = (type(c).__name__, c)",
    "proxy_reversed_read": "log = []\nclass M:\n    def __getattribute__(self, n):\n        for _ in (): pass\n        log.append('ga'); return object.__getattribute__(self, n)\n"
                           "    def __getitem__(self, k): return k\n    def __reversed__(self):\n        log.append('rev'); return iter('z') if len(log) < 3 else 42\n"
                           "p = type(type.__dict__)(M())\nresult = (list(reversed(p)), p.__reversed__(), log)",
    "proxy_machine_calls": "log = []\nclass M:\n    def __getitem__(self, k):\n        for _ in (): pass\n        log.append('get'); return k * 2\n"
                           "    def __iter__(self):\n        for _ in (): pass\n        log.append('iter'); return iter('ab')\n"
                           "    def __len__(self):\n        for _ in (): pass\n        log.append('len'); return 2\n"
                           "class R(M):\n    def __reversed__(self):\n        for _ in (): pass\n        log.append('rev'); return iter('z')\n"
                           "p = types.MappingProxyType(R())\n"
                           "try: reversed(types.MappingProxyType(M()))\nexcept AttributeError as e: missing = type(e).__name__\n"
                           "result = (p['k'], tuple(p), [x for x in p], len(p), list(reversed(p)), missing, log)",
    "proxy_forward": "class M:\n    def __getitem__(self, k):\n        for _ in range(2): pass\n        return {'k': 1}[k]\n"
                     "    def get(self, k, d=None):\n        for _ in range(2): pass\n        return d\n"
                     "    def keys(self): return ['k']\n    def values(self): return [1]\n    def items(self): return [('k', 1)]\n"
                     "    def copy(self): return ['copy']\n"
                     "p = types.MappingProxyType(M())\ntry: p['z']\nexcept KeyError as e: z = 'KeyError: ' + str(e.args[0])\n"
                     "result = (p['k'], p.get('k', 0), p.keys(), p.values(), p.items(), p.copy(), z)",
    "proxy_reflected": "class M(dict):\n    def __eq__(self, other):\n        for _ in range(2): pass\n        return ('eq', type(other).__name__)\n"
                       "p = types.MappingProxyType({'a': 1})\n"
                       "result = ({} == types.MappingProxyType(M()), {'a': 1} == p == {'a': 1}, [] == p, 1 != p)",
    "proxy_contains_calls": "log = []\nclass M(dict):\n    def __contains__(s, k):\n        for _ in (): pass\n"
                            "        log.append(k)\n        return k == 'k'\n"
                            "v = type(type.__dict__)(M())\nresult = ('k' in v, 'z' in v, log)",
    "proxy_declined_calls": "log = []\nclass K:\n    def __init__(s, n): s.n = n\n    def __hash__(s): return 1\n"
                            "    def __eq__(s, o):\n        for _ in range(2): pass\n"
                            "        log.append(s.n + getattr(o, 'n', '?')); return s.n == getattr(o, 'n', None)\n"
                            "class E:\n    def __eq__(s, o):\n        for _ in range(2): pass\n        log.append('E'); return NotImplemented\n"
                            "p = types.MappingProxyType({K('a'): K('b')})\n"
                            "result = (p.__eq__({K('a'): K('b')}), p.__contains__(K('a')), E() == p, log)",
    "proxy_compare": "class M(dict):\n    def __eq__(self, other):\n        for _ in range(2): pass\n        return 'eq'\n"
                     "class O:\n    def __eq__(self, other):\n        for _ in range(2): pass\n        return type(other).__name__\n"
                     "result = (types.MappingProxyType(M()) == {}, types.MappingProxyType({'a': 1}) == O(), types.MappingProxyType({}) != {})",
    "class_dict_proxy": "class A:\n    x = 1\nA.__dict__['x'] = 2",
    "function_ctor": "def f(): return x\ng = types.FunctionType(f.__code__, {'x': 5}, 'g')\nresult = (g(), g.__name__)",
    "proxy_hash": ("log = []\nclass HD(dict):\n    def __hash__(self):\n        for _ in (): pass\n        log.append('h')\n        return 77\n"
                   "result = (hash(type(type.__dict__)(HD())), log)"),
    "function_call_wrapper": "log = []\ndef add(a, b=1):\n    for _ in (): pass\n    log.append((a, b))\n    return a + b\n"
                             "result = (add.__call__(1), add.__call__.__call__(1, b=5), type(add).__call__(add, 2), len.__call__('abcd'), log)",
    "function_module_code": "g = {'x': 5, 'log': []}\nm = types.FunctionType(compile('def f(): return x\\nlog.append(f())\\nz = x', '<m>', 'exec'), g)\n"
                            "e = types.FunctionType(compile('x * 4', '<e>', 'eval'), g)\nresult = (m(), e(), [m() for _ in (0,)] and g['log'], g['z'])",
    "function_genexp_code": "log = []\nclass It:\n    def __iter__(self):\n        for _ in (): pass\n        log.append('iter')\n        return iter(range(2))\n"
                            "g = types.FunctionType((x * 10 for x in ()).gi_code, {})(It())\nresult = (list(g), log, g.__qualname__)",
    "code_replace": "def f(): pass\nresult = f.__code__.replace(co_name='g').co_name",
    "notimplemented_ctor": 'result = type(NotImplemented)() is NotImplemented',
    "none_ctor": 'result = type(None)() is None',
    "classmethod_descr_repr": "result = repr(dict.__dict__['fromkeys'])",
    "classmethod_descr_call": "result = dict.__dict__['fromkeys'](dict, 'ab')",
    "classmethod_descr_get": "result = dict.__dict__['fromkeys'].__get__(None, dict)('a')",
    "classmethod_descr_instance": "result = dict.__dict__['fromkeys'].__get__({})('x')",
    "classmethod_descr_objclass": "d = dict.__dict__['fromkeys']\nresult = (d.__objclass__ is dict, d.__name__, d.__qualname__, callable(d))",
    "classmethod_descr_no_arg": "dict.__dict__['fromkeys']()",
    "classmethod_descr_named": "dict.__dict__['fromkeys'].__self__",
    "classmethod_descr_not_type": "dict.__dict__['fromkeys'](1, 'a')",
    "classmethod_descr_not_subtype": "dict.__dict__['fromkeys'](int, 'a')",
    "getset_get": "result = int.__dict__['real'].__get__(3)",
    "getset_readonly": "int.__dict__['real'].__set__(3, 4)",
    "member_unset": "class S:\n    __slots__ = ('a',)\nS.a.__get__(S())",
    "member_set": "class S:\n    __slots__ = ('a',)\ns = S()\nS.a.__set__(s, 7)\nresult = (s.a, S.a.__name__, S.a.__objclass__ is S)",
    "method_descr_wrong_type": 'str.join(1, [])',
    "method_descr_no_arg": 'object.__format__()',
    "method_keywords_first": '"a".capitalize(1, x=1)',
    "wrapper_keywords": '(1).__setattr__("a", 1, x=1)',
    "frozenset_search": "class K:\n    def __init__(self, n): self.n = n\n    def __eq__(self, o): return isinstance(o, K) and o.n == self.n\n    def __hash__(self): return 1\nf = lambda n: frozenset({K(n)})\nresult = [[f(1), f(2)].index(f(2)), f(2) in (f(1),), {f(1): 1} == {f(1): 1}, len(set([f(1), f(1)])), len({f(1): 0}.keys() & [f(1)])]",
    "pair_slots": "class K:\n    def __init__(self, n): self.n = n\n    def __eq__(self, o): return isinstance(o, K) and o.n == self.n\n    def __hash__(self): return 1\nd = {(K(1),): 0}\nd.__setitem__((K(1),), 1)\ndict.__setitem__(d, (K(1),), 2)\nresult = [(K(1),) in reversed([(K(1),)]), (K(1),) in d.values(), (K(3),) in d.values(), list(d.values())]",
    "iterated_hashes": "log = []\nclass K:\n    def __init__(self, n): self.n = n\n    def __eq__(self, o): log.append(self.n); return isinstance(o, K) and o.n == self.n\n    def __hash__(self): log.append('h'); return self.n\nd = {K(1): 1, K(2): 2}\nlog.clear()\nresult = [len(set(iter(d.keys()))), len(dict(reversed(d.items()))), len(set(zip(d))), len(set(d)), log]",
    "view_sources": "log = []\nclass K:\n    def __init__(self, n): self.n = n\n    def __hash__(self): return self.n\n    def __lt__(self, o): return self.n < o.n\n    def __index__(self): log.append('i'); return self.n\nd = {K(2): 2, K(1): 1}\nresult = [sorted(bytearray(set(d))), bytes(d.keys()), [(k.n, v) for k, v in sorted(d.items())], log]",
    "set_arguments": "log = []\nclass K:\n    def __init__(self, n): self.n = n\n    def __eq__(self, o): log.append(self.n); return isinstance(o, K) and o.n == self.n\n    def __hash__(self): log.append('h'); return self.n % 2\ns = {K(1), K(2)}\nlog.clear()\nu = s.union([K(5)], {K(1)})\nt = {K(1)}\nt.update([K(3)], 'ab', range(2))\nresult = [sorted(k.n for k in u), sorted(log, key=str), len(t)]",
    "frozenset_key": "class K:\n    def __init__(self, n): self.n = n\n    def __eq__(self, o): return isinstance(o, K) and o.n == self.n\n    def __hash__(self): return 1\nd = {frozenset({K(1), K(2)}): 'a', (frozenset({K(3)}),): 'b'}\nresult = [d.get(frozenset({K(2), K(1)})), d.get(frozenset({K(1), K(4)})), (frozenset({K(3)}),) in d]",
    "length_keyword": "class W:\n    def __index__(self): return 2\nresult = (5).to_bytes(W(), byteorder='big')",
    "round_digits": "class I:\n    def __init__(self, n): self.n = n\n    def __index__(self): return self.n\nresult = [(1.25).__round__(I(1)), int.__round__(1257, I(-2))]",
    "view_value_order": "log = []\nclass I:\n    def __init__(self, n): self.n = n\n    def __index__(self):\n        log.append(('index', self.n))\n        if self.n is None: raise OverflowError\n        return self.n\nm = memoryview(bytearray(2))\nm.__setitem__(I(1), I(66))\ntry: m[0] = I(None)\nexcept ValueError as e: log.append(str(e)[12:25])\nresult = log[:2] + [chr(m[1]), log[-1]]",
    "frozen_pairs": "class Key:\n    def __hash__(self): return 1\nf = frozendict([(Key(), 'a'), (2, 'b')])\nresult = [f.get(k) for k in f]",
    "view_item_key": "class Key:\n    def __index__(self): return 1\nresult = memoryview(b'abc').__getitem__(Key())",
    "view_index_bound": "class Bound:\n    def __index__(self): return 2\nresult = memoryview(b'abcb').index(98, Bound())",
    "replace_count": "class Count:\n    def __index__(self): return 2\nresult = 'aaa'.replace('a', 'b', count=Count())",
    "flag_truth": "class Flag:\n    def __bool__(self): return True\nresult = 'a\\nb'.splitlines(Flag())",
    "flag_order": "class Flag:\n    def __bool__(self): raise KeyError('flag')\n(3).to_bytes(1, 5, signed=Flag())",
    "group_keywords": "ExceptionGroup('a', [ValueError()]).split(ValueError, x=1)",
    "argument_none_name": "Exception().add_note(None)",
    "bytes_eq_declines": "result = (b'a'.__eq__(bytearray(b'a')), b'a' == bytearray(b'a'))",
    "unequal_truth": "class T:\n    def __bool__(s): return False\nclass A:\n    def __eq__(s, o): return T()\nresult = A().__ne__(1)",
    "keywords_after_instance": "str.count(1, x=1)",
    "singleton_new_keywords": "type(None).__new__(type(None), x=1)",
    "frame_locals_keywords": "def g():\n    try:\n        raise ValueError\n    except ValueError as e:\n        return e.__traceback__.tb_frame.f_locals\ng().pop(y=1)",
    "function_new": "def f(x): return x + 1\nF, M, C = types.FunctionType, types.MethodType, types.CellType\n"
                    "result = (F.__new__(F, f.__code__, {})(2), M.__new__(M, f, 5)(), C.__new__(C, 3).cell_contents, '__new__' in F.__dict__, f.__init__(1, 2))",
    "wrapper_descr_no_arg": 'int.__index__()',
    "nonslot_dunder_kinds": "k = lambda t, n: type(vars(t)[n]).__name__\n"
                            "result = (k(property, '__set_name__'), k(memoryview, '__enter__'), k(memoryview, '__exit__'), k(memoryview, '__len__'))",
    "method_descr_objclass": 'result = (str.join.__objclass__ is str, str.join.__name__, str.join.__qualname__)',
    "wrapper_descr_call": "result = (str.__dict__['__add__']('a', 'b'), object.__init__.__objclass__ is object)",
    "method_wrapper_self": 'o = object()\nresult = (o.__str__.__self__ is o, o.__str__.__name__)',
    "view_descriptors": "d = {1: 2}\nks = [type(v) for v in (d.keys(), d.values(), d.items())]\nresult = ([type(k.__dict__['mapping']).__name__ for k in ks], ['isdisjoint' in k.__dict__ for k in ks], ['__contains__' in k.__dict__ for k in ks], ks[0].__dict__['mapping'].__get__(d.keys()) == d, type(staticmethod.__dict__['__dict__']).__name__)",
    "generator_wrappers": "def g(): yield 1\nx = g()\nresult = (type(x.__next__).__name__, type(x.__iter__).__name__, type(x.send).__name__, x.__next__.__objclass__.__name__, hasattr(x.__next__, '__module__'))",
    "class_slot_bound": 'class C: pass\nresult = (type(C.__call__).__name__, type(C.__subclasses__).__name__)',
    "descriptor_kinds": 'async def c(): pass\nasync def a(): yield\nk = lambda t, n: type(vars(t)[n]).__name__\n'
                        'o = c(); o.close()\nresult = (k(bytes, "__bytes__"), k(type(o), "cr_origin"), k(type(a()), "ag_running"), '
                        'k(type(o), "cr_running"))',
    "builtin_self": 'l = []\nresult = (len.__self__.__name__, l.append.__self__ is l)',
    "generator_no_ctor": 'types.GeneratorType()',
    "function_no_subclass": 'class F(types.FunctionType): pass',
    "traceback_fields": 'def f(): 1 / 0\ntry:\n    f()\nexcept ZeroDivisionError as e:\n    tb = e.__traceback__\nresult = (tb.tb_frame.f_code.co_name, tb.tb_next.tb_frame.f_code.co_name, tb.tb_next.tb_next)',
    "frame_back": 'from harness import host\ndef f(): return host.frame().f_back.f_code.co_name\ndef g(): return f()\nresult = g()'
}




def generated(p):
    return intrinsic(p["name"])


def run(p):
    if "case" not in p:
        return generated(p)
    namespace = {"types": types}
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
