--------------------------- MODULE IntrinsicTypes ---------------------------
(***************************************************************************)
(* The standard interpreter types, as The Python Standard Library          *)
(* specifies them (library/types.html#standard-interpreter-types): each    *)
(* name of the types module is the type of the objects it describes,       *)
(* defined in builtins except GenericAlias (types) and UnionType (typing); *)
(* LambdaType is FunctionType and BuiltinMethodType is                     *)
(* BuiltinFunctionType; MethodType, ModuleType, CellType, FunctionType,    *)
(* and MappingProxyType construct their objects, a mapping proxy being a   *)
(* read-only live view of its mapping, whose item reads and get, keys,     *)
(* values, items, and copy call the mapping's own methods; NoneType and    *)
(* NotImplementedType return their singletons; the method, wrapper,        *)
(* class-method, getset, and member descriptors bind and check their owner *)
(* class; tracebacks and frames link to their neighbors; and generator and *)
(* function types neither construct nor subclass.                          *)
(*                                                                         *)
(* A program makes a sample object for each name of NAMES and reports its  *)
(* type's __name__, whether the name is that type, the type's __module__,  *)
(* and whether the sample is an instance of the name; or runs one of the   *)
(* sources of CASES in a fresh namespace. The outcome is the repr of that  *)
(* tuple or of the case's result, or the exception and its message.        *)
(***************************************************************************)
EXTENDS Integers, Sequences

VARIABLES program, outcome
vars == <<program, outcome>>

Kind == [FunctionType |-> "function", LambdaType |-> "function", GeneratorType |-> "generator",
         CoroutineType |-> "coroutine", AsyncGeneratorType |-> "async_generator", CodeType |-> "code",
         CellType |-> "cell", MethodType |-> "method", BuiltinFunctionType |-> "builtin_function_or_method",
         BuiltinMethodType |-> "builtin_function_or_method", WrapperDescriptorType |-> "wrapper_descriptor",
         MethodWrapperType |-> "method-wrapper", NotImplementedType |-> "NotImplementedType",
         MethodDescriptorType |-> "method_descriptor", ClassMethodDescriptorType |-> "classmethod_descriptor",
         ModuleType |-> "module", TracebackType |-> "traceback", FrameType |-> "frame",
         GetSetDescriptorType |-> "getset_descriptor", MemberDescriptorType |-> "member_descriptor",
         MappingProxyType |-> "mappingproxy", EllipsisType |-> "ellipsis", NoneType |-> "NoneType",
         GenericAlias |-> "GenericAlias", UnionType |-> "Union", FrameLocalsProxyType |-> "FrameLocalsProxy"]
Module(n) == CASE n = "GenericAlias" -> "types" [] n = "UnionType" -> "typing" [] OTHER -> "builtins"


Cases == {"method_ctor", "method_not_callable", "module_ctor", "module_bad_name", "cell_empty", "cell_set",
          "cell_shared", "proxy_readonly", "proxy_live", "proxy_bad", "proxy_or", "proxy_copy", "proxy_compare", "proxy_forward", "proxy_reflected", "proxy_declined_calls", "proxy_contains_calls", "proxy_machine_calls", "proxy_reversed_read",
          "class_dict_proxy", "function_ctor", "function_module_code", "function_call_wrapper", "proxy_hash", "function_genexp_code",
          "code_replace", "notimplemented_ctor", "none_ctor",
          "classmethod_descr_repr", "classmethod_descr_call", "classmethod_descr_get",
          "classmethod_descr_instance", "classmethod_descr_objclass", "classmethod_descr_no_arg", "classmethod_descr_named",
          "classmethod_descr_not_type", "classmethod_descr_not_subtype", "getset_get", "getset_readonly",
          "member_unset", "member_set", "method_descr_wrong_type", "method_descr_objclass", "method_descr_no_arg", "method_keywords_first", "function_new", "frame_locals_keywords", "keywords_after_instance", "singleton_new_keywords", "argument_none_name", "bytes_eq_declines", "unequal_truth", "group_keywords", "flag_truth", "flag_order", "replace_count", "view_index_bound", "view_item_key", "frozen_pairs", "view_value_order", "round_digits", "length_keyword", "frozenset_key", "frozenset_search", "pair_slots", "iterated_hashes", "view_sources", "set_arguments", "wrapper_keywords",
          "wrapper_descr_no_arg", "nonslot_dunder_kinds",
          "wrapper_descr_call", "method_wrapper_self", "generator_wrappers", "view_descriptors", "class_slot_bound", "descriptor_kinds", "builtin_self", "generator_no_ctor",
          "function_no_subclass", "traceback_fields", "frame_back"}
Programs == [name : DOMAIN Kind]
            \cup [case : Cases]

Pending == "pending"

Generated(p) == "('" \o Kind[p.name] \o "', True, '" \o Module(p.name) \o "', True)"

Case(c) ==
    CASE c = "method_ctor" -> "(True, True, 1)"
      [] c = "method_not_callable" -> "TypeError: first argument must be callable"
      [] c = "module_ctor" -> "('m', 'doc', 1, \"<module 'm'>\")"
      [] c = "module_bad_name" -> "TypeError: module() argument 'name' must be str, not int"
      [] c = "cell_empty" -> "ValueError: Cell is empty"
      [] c = "cell_set" -> "2"
      [] c = "cell_shared" -> "5"
      [] c = "proxy_readonly" -> "TypeError: 'mappingproxy' object does not support item assignment"
      [] c = "proxy_live" -> "(2, 2, True, 0)"
      [] c = "proxy_bad" -> "TypeError: mappingproxy() argument must be a mapping, not list"
      [] c = "proxy_or" -> "{'a': 1, 'b': 2}"
      [] c = "proxy_copy" -> "('dict', {'a': 1})"
      \* == and != compare the mapping, an exact dict reaching the other operand as a copy.
      [] c = "proxy_compare" -> "('eq', 'dict', False)"
      \* Item reads and get, keys, values, items, copy call the mapping's own methods.
      [] c = "proxy_forward" -> "(1, 0, ['k'], [1], [('k', 1)], ['copy'], 'KeyError: z')"
      \* A builtin on the left declines: the proxy compares its mapping with it.
      [] c = "proxy_reflected" -> "(('eq', 'dict'), True, False, True)"
      \* Its __eq__ and __contains__, and its reflected == after a declining
      \* __eq__, run the mapping's keys' and values' Python methods.
      [] c = "proxy_declined_calls" -> "(True, True, False, ['aa', 'bb', 'aa', 'E', 'E'])"
      \* in searches the mapping, by its Python __contains__.
      [] c = "proxy_contains_calls" -> "(True, False, ['k', 'z'])"
      \* Its [], iteration and len are its mapping's, reversed its __reversed__.
      [] c = "proxy_reversed_read" -> "(['z'], 42, ['ga', 'rev', 'ga', 'rev'])"
      [] c = "proxy_machine_calls" -> "('kk', ('a', 'b'), ['a', 'b'], 2, ['z'], 'AttributeError', ['get', 'iter', 'iter', 'len', 'rev'])"
      [] c = "class_dict_proxy" -> "TypeError: 'mappingproxy' object does not support item assignment"
      [] c = "function_ctor" -> "(5, 'g')"
      [] c = "function_call_wrapper" -> "(2, 6, 3, 4, [(1, 1), (1, 5), (2, 1)])"
      \* hash() of a mappingproxy is its mapping's, by the mapping's __hash__
      [] c = "proxy_hash" -> "(77, ['h'])"
      [] c = "function_module_code" -> "(None, 20, [5, 5], 5)"
      [] c = "function_genexp_code" -> "([0, 10], ['iter'], '<genexpr>')"
      [] c = "code_replace" -> "'g'"
      [] c = "notimplemented_ctor" -> "True"
      [] c = "none_ctor" -> "True"
      [] c = "classmethod_descr_repr" -> "\"<method 'fromkeys' of 'dict' objects>\""
      [] c = "classmethod_descr_call" -> "{'a': None, 'b': None}"
      [] c = "classmethod_descr_get" -> "{'a': None}"
      [] c = "classmethod_descr_instance" -> "{'x': None}"
      [] c = "classmethod_descr_objclass" -> "(True, 'fromkeys', 'dict.fromkeys', True)"
      [] c = "classmethod_descr_no_arg" -> "TypeError: descriptor 'fromkeys' of 'dict' object needs an argument"
      [] c = "classmethod_descr_named" -> "AttributeError: 'classmethod_descriptor' object has no attribute '__self__'"
      [] c = "classmethod_descr_not_type" -> "TypeError: descriptor 'fromkeys' for type 'dict' needs a type, not a 'int' as arg 2"
      [] c = "classmethod_descr_not_subtype" -> "TypeError: descriptor 'fromkeys' requires a subtype of 'dict' but received 'int'"
      [] c = "getset_get" -> "3"
      [] c = "getset_readonly" -> "AttributeError: attribute 'real' of 'int' objects is not writable"
      [] c = "member_unset" -> "AttributeError: 'S' object has no attribute 'a'"
      [] c = "member_set" -> "(7, 'a', True)"
      [] c = "method_descr_wrong_type" -> "TypeError: descriptor 'join' for 'str' objects doesn't apply to a 'int' object"
      [] c = "method_descr_objclass" -> "(True, 'join', 'str.join')"
      [] c = "method_descr_no_arg" -> "TypeError: unbound method object.__format__() needs an argument"
      \* A method of positional parameters refuses keywords before counting, naming its owner
      [] c = "method_keywords_first" -> "TypeError: str.capitalize() takes no keyword arguments"
      \* A slot wrapper, bound or not, refuses keywords as a wrapper
      [] c = "wrapper_keywords" -> "TypeError: wrapper __setattr__() takes no keyword arguments"
      \* function, method and cell have their own __new__, so object.__init__ accepts extra arguments
      [] c = "function_new" -> "(3, 6, 3, True, None)"
      \* A frame locals proxy's mapping methods name it, its __setitem__ is a slot wrapper
      [] c = "frame_locals_keywords" -> "TypeError: FrameLocalsProxy.pop() takes no keyword arguments"
      \* A built-in method checks its instance before refusing keywords
      [] c = "keywords_after_instance" -> "TypeError: descriptor 'count' for 'str' objects doesn't apply to a 'int' object"
      \* A singleton's __new__ counts keywords as arguments
      [] c = "singleton_new_keywords" -> "TypeError: NoneType takes no arguments"
      \* An argument type error names None as None
      [] c = "argument_none_name" -> "TypeError: add_note() argument must be str, not None"
      \* bytes.__eq__ declines a bytearray, which answers == itself
      [] c = "bytes_eq_declines" -> "(NotImplemented, True)"
      \* object.__ne__ negates the truth of __eq__'s result
      [] c = "unequal_truth" -> "True"
      \* Exception group methods refuse keywords
      [] c = "group_keywords" -> "TypeError: BaseExceptionGroup.split() takes no keyword arguments"
      \* A flag argument's __bool__ runs on the machine, after earlier parameters
      [] c = "flag_truth" -> "['a\\n', 'b']"
      [] c = "flag_order" -> "TypeError: to_bytes() argument 'byteorder' must be str, not int"
      [] c = "replace_count" -> "'bba'"
      [] c = "view_index_bound" -> "3"
      [] c = "view_item_key" -> "98"
      [] c = "frozen_pairs" -> "['a', 'b']"
      [] c = "view_value_order" -> "[('index', 1), ('index', 66), 'B', 'invalid value']"
      [] c = "round_digits" -> "[1.2, 1300]"
      [] c = "length_keyword" -> "b'\\x00\\x05'"
      [] c = "frozenset_key" -> "['a', None, True]"
      [] c = "frozenset_search" -> "[1, False, True, 1, 1]"
      [] c = "pair_slots" -> "[True, False, False, [2]]"
      [] c = "iterated_hashes" -> "[2, 2, 2, 2, ['h', 'h', 'h', 'h', 'h', 'h']]"
      [] c = "view_sources" -> "[[1, 2], b'\\x02\\x01', [(1, 1), (2, 2)], ['i', 'i', 'i', 'i']]"
      [] c = "set_arguments" -> "[[1, 2, 5], [1, 1, 1, 1, 3, 'h', 'h', 'h', 'h'], 6]"
      [] c = "wrapper_descr_no_arg" -> "TypeError: descriptor '__index__' of 'int' object needs an argument"
      [] c = "nonslot_dunder_kinds" -> "('method_descriptor', 'method_descriptor', 'method_descriptor', 'wrapper_descriptor')"
      [] c = "wrapper_descr_call" -> "('ab', True)"
      [] c = "method_wrapper_self" -> "(True, '__str__')"
      \* a generator's special methods bind as method-wrappers, its others as builtin methods
      [] c = "generator_wrappers" -> "('method-wrapper', 'method-wrapper', 'builtin_function_or_method', 'generator', False)"
      \* view classes hold mapping and, set-like ones, isdisjoint and __contains__; staticmethod its __dict__
      [] c = "view_descriptors" -> "(['getset_descriptor', 'getset_descriptor', 'getset_descriptor'], [True, False, True], [True, False, True], True, 'getset_descriptor')"
      [] c = "class_slot_bound" -> "('method-wrapper', 'builtin_function_or_method')"
      [] c = "descriptor_kinds" -> "('method_descriptor', 'member_descriptor', 'member_descriptor', 'getset_descriptor')"
      [] c = "builtin_self" -> "('builtins', True)"
      [] c = "generator_no_ctor" -> "TypeError: cannot create 'generator' instances"
      [] c = "function_no_subclass" -> "TypeError: type 'function' is not an acceptable base type"
      [] c = "traceback_fields" -> "('<module>', 'f', None)"
      [] c = "frame_back" -> "'g'"

Run(p) == IF "case" \in DOMAIN p THEN Case(p.case) ELSE Generated(p)

Init == program \in Programs /\ outcome = Pending
Execute == outcome = Pending /\ outcome' = Run(program) /\ UNCHANGED program
Spec == Init /\ [][Execute]_vars

-----------------------------------------------------------------------------
Done == outcome # Pending
\* The aliases name the same type as what they alias.
Aliases == Kind["LambdaType"] = Kind["FunctionType"] /\ Kind["BuiltinMethodType"] = Kind["BuiltinFunctionType"]
\* Every name is the type of its sample.
Identity == Done /\ "name" \in DOMAIN program => outcome = Generated(program)
=============================================================================
