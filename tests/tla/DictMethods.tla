---------------------------- MODULE DictMethods -----------------------------
(***************************************************************************)
(* Dictionaries and dictionary views, as the Built-in Types chapter        *)
(* specifies them (library/stdtypes.html#mapping-types-dict and            *)
(* #dictionary-view-objects): dict() builds from a mapping (or any         *)
(* object with keys()), an iterable of pairs, and keywords, later keys     *)
(* winning; keys must be hashable, and equal keys (1, 1.0, True) are       *)
(* one key keeping its first spelling; a dict remembers insertion          *)
(* order, which reassignment keeps and deletion forgets; d | other and     *)
(* update() (and |=, which also takes pairs and a mapping's keys()) keep   *)
(* the left operand's order, give the right operand's values, and append   *)
(* its new keys in its order; equality ignores order and dicts are        *)
(* unordered and unhashable; get, setdefault, pop (hashing its key once,  *)
(* but not in an empty dict), popitem (last in, first out), fromkeys       *)
(* (hashing and setting each key before taking the next), copy (shallow), *)
(* clear, a merge into an empty dict comparing no keys, and into one with  *)
(* keys a colliding key by its Python __eq__, before its value replaces   *)
(* an equal key's, a change of the merged dict's size raising             *)
(* RuntimeError, reversed(), and __missing__ in subclasses, also a        *)
(* staticmethod's or classmethod's, which dict.__getitem__ called on an   *)
(* instance also calls, as starred, its methods                            *)
(* bound to it, behave as documented, a missing key raising KeyError,      *)
(* a present key of the same hash compared by its Python __eq__ (which     *)
(* loops) in get, setdefault, pop and a set's add, discard and remove,     *)
(* and in a subscript, in, get, setdefault, pop, store and deletion of     *)
(* a dict subclass keeping dict's methods, its __missing__ called once     *)
(* none is equal, a key's Python __hash__ called once by a dict            *)
(* subclass's subscript, store and deletion, a tuple key hashing its       *)
(* items in order, depth first, and keeping its hash unless an item        *)
(* fails; and keys(), values(), and items() are live views, keys and       *)
(* items set-like (their operators accept any iterable and return          *)
(* sets; |, - and ^ make a set of the left operand, then update it, so     *)
(* an exact dict's keys call no __hash__, and & tests each item of the     *)
(* smaller operand in the view, then adds it) with a mapping attribute,    *)
(* values not.                                                             *)
(*                                                                         *)
(* A program builds dicts d1 and d2 from two maps of at most two entries   *)
(* over keys 1, 2, 3 and values 10, 20 and applies one of OPS: d1 | d2,    *)
(* d1.update(d2), d1 |= d2 (and whether d1 is the same object), d1 == d2,  *)
(* the sorted results of the view operators &, |, -, ^ on keys and &, - on *)
(* items, d1.keys() <= d2.keys(), isdisjoint (it walks its argument, or    *)
(* the view when that is a longer set, until an element is found), or the  *)
(* values and reversed                                                     *)
(* items of views taken before d1.update(d2); or runs one of the sources   *)
(* of CASES in a fresh namespace. The outcome is the repr of that result   *)
(* or of the case's result, or the exception and its message.              *)
(***************************************************************************)
EXTENDS Integers, Sequences, FiniteSets, TLC

VARIABLES program, outcome
vars == <<program, outcome>>

KS == {1, 2, 3}
VS == {10, 20}
Maps == {<<>>} \cup {<<<<k, v>>>> : k \in KS, v \in VS}
        \cup {<<<<k1, v1>>, <<k2, v2>>>> : <<k1, k2>> \in {q \in KS \X KS : q[1] # q[2]}, v1 \in VS, v2 \in VS}
Ops == {"merge", "update", "ior", "equal", "keys_and", "keys_or", "keys_sub", "keys_xor", "items_and",
        "items_sub", "keys_le", "keys_disjoint", "values_list", "reversed_items"}

R(n) == ToString(n)
B(b) == IF b THEN "True" ELSE "False"
RECURSIVE Join(_)
Join(s) == IF s = <<>> THEN "" ELSE IF Len(s) = 1 THEN Head(s) ELSE Head(s) \o ", " \o Join(Tail(s))
List(s) == "[" \o Join(s) \o "]"

Keys(m) == {m[i][1] : i \in DOMAIN m}
Items(m) == {m[i] : i \in DOMAIN m}
Get(m, k) == m[CHOOSE i \in DOMAIN m : m[i][1] = k][2]
Item(e) == "(" \o R(e[1]) \o ", " \o R(e[2]) \o ")"
Show(m) == "{" \o Join([i \in DOMAIN m |-> R(m[i][1]) \o ": " \o R(m[i][2])]) \o "}"

\* The left map's keys in its order with the right map's values, then the
\* right map's new keys in its order.
Merge(a, b) == [i \in DOMAIN a |-> IF a[i][1] \in Keys(b) THEN <<a[i][1], Get(b, a[i][1])>> ELSE a[i]]
               \o SelectSeq(b, LAMBDA e : e[1] \notin Keys(a))

\* Sets are shown sorted, as the program sorts them.
SortedKeys(S) == List([i \in 1..Len(SelectSeq(<<1, 2, 3>>, LAMBDA k : k \in S)) |->
                       R(SelectSeq(<<1, 2, 3>>, LAMBDA k : k \in S)[i])])
AllItems == [i \in 1..6 |-> <<(i - 1) \div 2 + 1, IF (i - 1) % 2 = 0 THEN 10 ELSE 20>>]
SortedItems(S) == LET s == SelectSeq(AllItems, LAMBDA e : e \in S) IN List([i \in DOMAIN s |-> Item(s[i])])
Reverse(s) == [i \in DOMAIN s |-> s[Len(s) + 1 - i]]


Cases == {"ctor_forms", "ctor_keys_attribute", "ctor_function_keys", "ctor_own_keys_calls", "ctor_asked_keys", "ior_keyed_mapping", "ior_explicit", "keys_not_iterable", "union_keyed", "ctor_iter_pairs", "ctor_iter_bad_pair", "ctor_listed_pairs", "ctor_iter_keywords", "ctor_iter_keywords_fails", "ctor_keys_listed", "ctor_equal", "ctor_bad_item", "ctor_bad_element", "ctor_two_positional", "fromkeys", "get_keyed_eq", "fromkeys_class", "fromkeys_iter_source", "update_bound_merge", "update_unbound",
          "fromkeys_shared", "fromkeys_hashed", "pairs_hashed", "values_equal", "values_nested_equal", "fromkeys_hash_fails", "missing_hook", "missing_slot", "missing_tuple", "keyerror", "keyerror_tuple", "unhashable_key", "get_default",
          "pop_default", "pop_missing", "hashed_key_methods", "equal_key_methods", "subclass_key_methods", "subclass_equal_key_methods", "subclass_missing_equal_keys", "getitem_key_calls", "subclass_hashed", "stored_key_methods", "tuple_key_hashed", "tuple_key_hash_fails", "tuple_key_equal", "popitem_lifo", "popitem_empty", "setdefault", "update_forms",
          "update_bad", "update_too_many", "or_non_dict", "ior_iterable", "ior_mapping", "merge_dict_iter", "copy_shallow", "merge_empty", "merge_equal_keys", "merge_mutated", "clear",
          "len_iter_reversed", "order_reinsert", "equality_ignores_order", "no_ordering", "unhashable_dict",
          "view_live", "view_mapping", "view_contains", "view_set_ops_iterable", "view_set_ops_return_set", "view_set_ops_calls", "view_iterable_calls", "view_method_calls",
          "values_no_set_ops", "values_equality", "items_unhashable_value", "items_set_op_unhashable",
          "view_changed_size", "view_reversed_type", "view_repr", "view_hash", "view_comparisons",
          "view_isdisjoint", "view_isdisjoint_walk", "repr_recursive", "iter_type_names", "dict_subclass_or",
          "keys_order_after_pop", "float_int_key", "nan_key"}
Programs == [op : Ops, a : Maps, b : Maps]
            \cup [case : Cases]

Pending == "pending"

Generated(p) ==
    LET a == p.a  b == p.b  m == Merge(a, b) IN
    CASE p.op \in {"merge", "update"} -> Show(m)
      [] p.op = "ior" -> "(" \o Show(m) \o ", True)"
      [] p.op = "equal" -> B(Items(a) = Items(b))
      [] p.op = "keys_and" -> SortedKeys(Keys(a) \cap Keys(b))
      [] p.op = "keys_or" -> SortedKeys(Keys(a) \cup Keys(b))
      [] p.op = "keys_sub" -> SortedKeys(Keys(a) \ Keys(b))
      [] p.op = "keys_xor" -> SortedKeys((Keys(a) \ Keys(b)) \cup (Keys(b) \ Keys(a)))
      [] p.op = "items_and" -> SortedItems(Items(a) \cap Items(b))
      [] p.op = "items_sub" -> SortedItems(Items(a) \ Items(b))
      [] p.op = "keys_le" -> B(Keys(a) \subseteq Keys(b))
      [] p.op = "keys_disjoint" -> B(Keys(a) \cap Keys(b) = {})
      \* Views see the update made after they were taken.
      [] p.op = "values_list" -> List([i \in DOMAIN m |-> R(m[i][2])])
      [] p.op = "reversed_items" -> List([i \in DOMAIN m |-> Item(Reverse(m)[i])])

Case(c) ==
    CASE c = "ctor_forms" -> "[{'one': 1, 'two': 2}, {'one': 1, 'two': 2}, {'one': 1, 'two': 2}, {'two': 2, 'one': 1}, {'one': 1, 'two': 2}, {'a': 'A', 'b': 'B'}]"
      [] c = "ctor_equal" -> "True"
      [] c = "ctor_bad_item" -> "ValueError: dictionary update sequence element #0 has length 3; 2 is required"
      [] c = "ctor_bad_element" -> "TypeError: object is not iterable"
      [] c = "ctor_iter_pairs" -> "[{'a': 3, 'b': 2}, {'x': 1, 'y': 'z'}]"
      [] c = "ctor_iter_bad_pair" -> "ValueError: dictionary update sequence element #1 has length 3; 2 is required"
      [] c = "ctor_listed_pairs" -> "[{'a': 1, 'b': 2}, {'x': 0, 'y': 3}, ['Cannot convert dictionary update sequence element #1 to a sequence']]"
      [] c = "ctor_iter_keywords" -> "[{'a': 0, 'b': 2}, {'a': 1, 'b': 3, 'c': 4}]"
      [] c = "ctor_iter_keywords_fails" -> "{'a': 1}"
      [] c = "ctor_two_positional" -> "TypeError: dict expected at most 1 argument, got 2"
      \* get/setdefault/pop of a str key compare a stored str subclass by its __eq__
      [] c = "get_keyed_eq" -> "(2, 2, [2, 1], 2, ['k', 'k', 'k', 'k'])"
      [] c = "update_unbound" -> "({1: 2, 'z': 0}, {1: 2, 3: 4}, [5], ['k', 1, 'k', 1])"
      [] c = "fromkeys_class" -> "(['n', 1, 'y', 2, 'y', 3], {1: 0, 2: 0, 3: 0}, 'F', {1: None, 2: None})"
      [] c = "fromkeys_iter_source" -> "({4: None}, F({4: 1}), {4: None}, ['i', 'i', 'i'])"
      \* A bound update merging a dict compares a colliding key by its __eq__, hashing none.
      [] c = "update_bound_merge" -> "([(1, 'b'), (2, 1)], [(1, 1), (1, 2), (1, 2), (2, 2)])"
      [] c = "fromkeys" -> "({'a': None, 'b': None}, {1: 0, 2: 0}, 'Missing')"
      [] c = "fromkeys_shared" -> "{'a': [1], 'b': [1]}"
      [] c = "fromkeys_hashed" -> "([1, 2, 3], [0, 0, 0], [1, 3, 1])"
      [] c = "pairs_hashed" -> "([1, 2, 3], ['d', 'b', 'c'], [1, 3, 1])"
      [] c = "values_equal" -> "(True, False, False, ['ab', 'cd'])"
      [] c = "values_nested_equal" -> "(True, False, ['ab', 'cd'])"
      [] c = "fromkeys_hash_fails" -> "(\"cannot use 'Unhashed' as a dict key (no)\", [1])"
      [] c = "missing_hook" -> "(1, 'zzzz', False, None)"
      [] c = "missing_slot" -> "(1, 'bb', 'cc', True)"
      [] c = "missing_tuple" -> "('s', (3, 3), ((1,), (1,)), True)"
      [] c = "keyerror" -> "KeyError: 'k'"
      [] c = "keyerror_tuple" -> "KeyError: (1,)"
      [] c = "unhashable_key" -> "TypeError: cannot use 'list' as a dict key (unhashable type: 'list')"
      [] c = "get_default" -> "(None, 'd', 0)"
      [] c = "pop_default" -> "(2, 'd', {})"
      [] c = "pop_missing" -> "KeyError: 1"
      [] c = "hashed_key_methods" -> "('x', 'x', 0, 1, [1, 2, 1, 1])"
      \* An equal key of the same hash is found by its Python __eq__.
      [] c = "equal_key_methods" -> "(1, 1, 0, 1, {}, 1, None, set(), ['b1b2', 'b1c1', 'a1a2', 'a1a3', 'a1x1', 'a1a4', 'b1b3'])"
      \* So is a key of a builtin type's subclass, by a subscript and in too.
      [] c = "subclass_equal_key_methods" -> "(2, True, False, 2, 1, 2, 1, ['a1b1', 'a1b2', 'b1b2', 'a1a3', 'a1x1', 'b1x1', 'a1b4', 'b1b4', 'a1a5', 'a1b6', 'b1b6'])"
      [] c = "subclass_missing_equal_keys" -> "([1, 'b1'], ['a1'], [2], ['a1a2', 'a1b1', 'missing b1', 'a1a3', 'a1c1', 'a1c2', 'c1c2'])"
      \* dict.__getitem__ hashes and compares a key on the machine, also
      \* starred, calling a staticmethod's or classmethod's __missing__.
      [] c = "getitem_key_calls" -> "([1, 'sb2', 2, 'Cc1', 'sc2', 'KeyError'], ['ha3', 'a1a3', 'hb2', 'a2b2', 'ha4', 'a2a4', 'hc1', 'hc2', 'a2c2', 'hc3', 'b1c3'])"
      [] c = "subclass_hashed" -> "(2, 0, 0, [4, 4, 4, 4, 5, 4])"
      [] c = "subclass_key_methods" -> "(1, True, None, 1, ['b1'], ['b1b2', 'b1c1', 'a1a2', 'a1a3', 'a1x1'])"
      \* A builtin key is compared by a stored key's Python __eq__, which stays.
      [] c = "stored_key_methods" -> "('b', True, True, False, ['E'], 1, [11, 11, 11, 22, 44, 44])"
      \* A tuple key hashes its items in order, depth first, once.
      [] c = "tuple_key_hashed" -> "(1, 1, 0, [1, 3, 1, 3, 4, 4])"
      [] c = "tuple_key_hash_fails" -> "(\"cannot use 'tuple' as a dict key (no)\", \"cannot use 'tuple' as a dict key (no)\", [1, 1])"
      \* A tuple key equal to a stored one is found by its items' Python __eq__,
      \* its hash just computed or kept.
      [] c = "tuple_key_equal" -> "(1, 2, False, 1, 1, 1, ['a1a2', 'b1b2', 'x1c1', 'a1a3', 'a1a3'])"
      [] c = "ctor_keys_attribute" -> "[{'a': 'aa'}, {'p': 1}, {'o': 'oo'}]"
      [] c = "ctor_function_keys" -> "(['keys', 'keys', 'keys'], 'not subscriptable', 'not subscriptable', 'not subscriptable')"
      \* An instance's own keys function is called alone, then __getitem__ of
      \* each key it lists, in order.
      [] c = "ctor_own_keys_calls" -> "({'c': 'cc'}, {'a': 'aa', 'b': 'bb'}, {'e': 'ee'}, ['k', 'a', 'b', 'k', 'c', 'k', 'e'])"
      \* A keys a Python __getattr__ gives is asked for twice, as the check
      \* and as keys()'s lookup; its AttributeError merges the pairs.
      \* |= is update() of the operand itself, a dict subclass's not
      \* iterating as a dict merged by its keys(), into a subclass too.
      \* A keys() returning no iterable is named by its class's qualified
      \* name, after a module other than builtins or __main__.
      \* | of a dict subclass not iterating as a dict merges a copy of the
      \* left operand's items with it by keys(), the left's builtin type.
      [] c = "union_keyed" -> "({'a': 'aa', 'q': 0, 'b': 'bb'}, frozendict({'a': 'aa', 'b': 'bb'}), 'dict', ['keys', 'b', 'a', 'keys', 'b', 'a', 'keys', 'b', 'a'])"
      [] c = "keys_not_iterable" -> "['make.<locals>.Local.keys() must return an iterable, not int', 'pkg.M.keys() must return an iterable, not int']"
      [] c = "ior_keyed_mapping" -> "({'a': 1, 'b': 2}, True, {'a': 1, 'b': 2}, ['keys', 'b', 'keys', 'b'])"
      [] c = "ctor_asked_keys" -> "({'a': 'aa'}, {'x': 1}, {'a': 'aa'}, ['keys', 'keys', 'a', 'keys', 'keys', 'a', 'keys'])"
      \* A mapping's keys are listed before the first is looked up (13.2.3 DictMerge).
      [] c = "ctor_keys_listed" -> "({'a': 'A', 'b': 'B'}, None, ['ka', 'kb', 'ga', 'gb', 'ka', 'kb', 'ga', 'gb'])"
      [] c = "popitem_lifo" -> "((3, 3), (2, 2), {1: 1})"
      [] c = "popitem_empty" -> "KeyError: 'popitem(): dictionary is empty'"
      [] c = "setdefault" -> "(None, 1, 1, {'a': None, 'b': 1})"
      [] c = "update_forms" -> "{'a': 'A', 'b': 'B', 'c': 3}"
      [] c = "update_bad" -> "TypeError: 'int' object is not iterable"
      [] c = "update_too_many" -> "TypeError: update expected at most 1 argument, got 2"
      [] c = "or_non_dict" -> "TypeError: unsupported operand type(s) for |: 'dict' and 'list'"
      [] c = "ior_iterable" -> "{'a': 1}"
      \* keys() first, then each key's __getitem__, in order
      [] c = "ior_mapping" -> "({'z': 0, 'a': 'aa', 'b': 'bb'}, True, ['keys', 'a', 'b'])"
      \* dict.__ior__ called explicitly, given its dict or bound to it, merges as |= does
      [] c = "ior_explicit" -> "(True, {'z': 0, 'a': 'aa', 'b': 'bb'}, True, {'y': 1, 'a': 'aa', 'b': 'bb'}, {'p': 1}, ['keys', 'a', 'b', 'keys', 'a', 'b'])"
      \* a dict subclass merges by its keys() and __getitem__ only when its
      \* __iter__ is its own
      [] c = "merge_dict_iter" -> "({'q': 1}, {'a': 'aa'}, {'a': 'aa'}, ['keys', 'a', 'keys', 'a'])"
      [] c = "copy_shallow" -> "({'k': [1]}, {'k': [1], 'n': 1})"
      \* A dict merged into an empty one, by dict(), **, a subclass, copy, |
      \* or update, gives its distinct keys comparing none; into a full one,
      \* each stored key of the hash compares itself with the new.
      [] c = "merge_equal_keys" -> "([('a1', 2), ('b1', 4)], 3, [('a1', 6), ('b1', 4)], ['a2b1', 'a1a2', 'a1b1', 'a1b2', 'b1b2', 'a1c1', 'b1c1', 'a1a3'])"
      [] c = "merge_mutated" -> "[('dict mutated during update', 2), ('dict mutated during update', 2)]" \* grown, then emptied
      [] c = "merge_empty" -> "([3, 3, 3, 3, 3], 3, 4, ['ab', 'ac', 'bc'])"
      [] c = "clear" -> "{}"
      [] c = "len_iter_reversed" -> "(4, ['one', 'two', 'three', 'four'], ['four', 'three', 'two', 'one'], [4, 3, 2, 1])"
      [] c = "order_reinsert" -> "{'one': 42, 'two': None}"
      [] c = "equality_ignores_order" -> "(True, False)"
      [] c = "no_ordering" -> "TypeError: '<' not supported between instances of 'dict' and 'dict'"
      [] c = "unhashable_dict" -> "TypeError: unhashable type: 'dict'"
      [] c = "view_live" -> "(['a', 'b'], [1, 2], [('a', 1), ('b', 2)], 2)"
      [] c = "view_mapping" -> "(True, 'mappingproxy', 1)"
      [] c = "view_contains" -> "(True, True, True, False)"
      [] c = "view_set_ops_iterable" -> "(['a'], ['a', 'b', 'x', 'y'], ['b'], ['b'])"
      [] c = "view_set_ops_return_set" -> "'set'"
      [] c = "view_set_ops_calls" -> "((1, 1, 2, 1), ['e2', 'h1', 'h2', 'e2', 'h1', 'h2', 'h2', 'e2', 'h2'])"
      [] c = "view_iterable_calls" -> "((1, 0, 3), ['g', 'h2', 'e2', 'h2', 'h1', 'h1', 'e1', 'h2', 'h3'])"
      [] c = "view_method_calls" -> "((1, 3, 1), ['h1', 'h5', 'h1', 'e1', 'h2', 'h9', 'h2', 'e2', 'h2'])"
      [] c = "values_no_set_ops" -> "TypeError: unsupported operand type(s) for &: 'dict_values' and 'set'"
      [] c = "values_equality" -> "(False, True, True)"
      [] c = "items_unhashable_value" -> "True"
      [] c = "items_set_op_unhashable" -> "TypeError: unhashable type: 'list'"
      [] c = "view_changed_size" -> "RuntimeError: dictionary changed size during iteration"
      [] c = "view_reversed_type" -> "'dict_reversekeyiterator'"
      [] c = "view_repr" -> "(\"dict_keys(['a'])\", 'dict_values([1])', \"dict_items([('a', 1)])\")"
      [] c = "view_hash" -> "TypeError: unhashable type: 'dict_keys'"
      [] c = "view_comparisons" -> "(True, True, True, False)"
      [] c = "view_isdisjoint" -> "(True, False)"
      [] c = "view_isdisjoint_walk" -> "(False, True, True, [1, 'g', 'iter'])"
      [] c = "repr_recursive" -> "\"{'self': {...}}\""
      [] c = "iter_type_names" -> "['dict_keyiterator', 'dict_keyiterator', 'dict_valueiterator', 'dict_itemiterator']"
      [] c = "dict_subclass_or" -> "'dict'"
      [] c = "keys_order_after_pop" -> "['b', 'c', 'a']"
      [] c = "float_int_key" -> "({1: 'bool'}, 'int')"
      [] c = "nan_key" -> "(1, False)"

Run(p) == IF "case" \in DOMAIN p THEN Case(p.case) ELSE Generated(p)

Init == program \in Programs /\ outcome = Pending
Execute == outcome = Pending /\ outcome' = Run(program) /\ UNCHANGED program
Spec == Init /\ [][Execute]_vars

-----------------------------------------------------------------------------
Done == outcome # Pending
IsOp == Done /\ "op" \in DOMAIN program

\* A merge holds each key of either map once, the right map's value winning,
\* with the left map's keys first in their order.
MergeLaw == IsOp =>
    LET a == program.a  b == program.b  m == Merge(a, b) IN
    /\ Keys(m) = Keys(a) \cup Keys(b)
    /\ Len(m) = Cardinality(Keys(m))
    /\ \A k \in Keys(b) : Get(m, k) = Get(b, k)
    /\ \A i \in DOMAIN a : m[i][1] = a[i][1]

\* Equal dicts have equal keys views; keys views compare as sets.
EqualKeys == IsOp /\ program.op = "equal" /\ outcome = "True" => Keys(program.a) = Keys(program.b)
=============================================================================
