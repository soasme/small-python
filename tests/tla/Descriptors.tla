----------------------------- MODULE Descriptors -----------------------------
(***************************************************************************)
(* Descriptors, as The Python Language Reference specifies them            *)
(* (reference/datamodel.html#implementing-descriptors and #descriptor-     *)
(* invocation): an object with any of __get__, __set__, and __delete__ in  *)
(* a class dictionary is a descriptor; one with __set__ or __delete__ is a *)
(* data descriptor, which takes precedence over the instance dictionary,   *)
(* while a non-data descriptor's __get__ runs only when the instance       *)
(* dictionary lacks the name, and a descriptor without __get__ is returned *)
(* itself. Instance binding calls __get__(a, type(a)), class binding       *)
(* __get__(None, A), super binding __get__(a, A) for the class after A;    *)
(* a class's metaclass binds its descriptor as __get__(A, M), a data       *)
(* descriptor before the class's own attribute, a non-data one after;      *)
(* assignment and deletion call __set__ and __delete__ (an AttributeError  *)
(* when a data descriptor lacks the one needed) or change the instance     *)
(* dictionary; assigning through the class replaces the descriptor.        *)
(*                                                                         *)
(* A program defines a descriptor class D with the methods in METHODS,     *)
(* each recording its arguments, its __get__ a function, a staticmethod   *)
(* or a callable instance, the last two called unbound as a plain function *)
(* is, then                                                                *)
(*                                                                         *)
(*     class B(base): x = D()    class A(B): pass  (or x = 999, for super) *)
(*     a = A()                   and, if dict, a.__dict__["x"] = "inst"    *)
(*                                                                         *)
(* with base object or list, and does a.x, getattr(a, "x"), getattr(a,     *)
(* "x", "dflt"), hasattr(a, "x"), A.x, super(A, a).x,                      *)
(* B.__dict__["x"].__get__(a), a.x = 1, del a.x, the same through         *)
(* object.__setattr__ and object.__delattr__, or A.x = 1; or, for         *)
(* metaget, makes B and A of metaclass M(type) holding x = D() instead,    *)
(* A holding x = "cls" when dict, and reads A.x. The outcome is the        *)
(* result (a descriptor call as                                            *)
(* get(instance, owner), set(instance, value), or delete(instance); the    *)
(* descriptor itself as D) or the exception, then a's dictionary after an  *)
(* assignment or deletion (A.__dict__["x"] after A.x = 1). When raises, a  *)
(* read's __get__ raises AttributeError, which the read names: x, and      *)
(* getattr with a default returns the default and hasattr False; or, when  *)
(* raises is "fallback", B's __getattr__ returning 'fallback' answers it.  *)
(* A.x is also read by getattr given a str subclass with a Python          *)
(* __hash__ (spelling hashed): the metaclass lookup hashes it once, and    *)
(* the class lookup, which a metaclass data descriptor with __get__        *)
(* skips, once again.                                                      *)
(***************************************************************************)
EXTENDS Naturals, Sequences

Names == {"get", "set", "delete"}
Ops == {"get", "getattr", "getattrd", "hasattr", "classget", "superget", "direct", "set", "del", "objset", "objdel", "classset", "metaget"}
Programs == {p \in [methods : SUBSET Names, dict : BOOLEAN, op : Ops, base : {"object", "list"}, raises : {"no", "yes", "fallback"},
                    get : {"function", "static", "callable"}, spelling : {"attr", "hashed"}] :
                /\ p.spelling = "hashed" => p.op \in {"classget", "metaget"}
                /\ p.raises # "no" => p.op \in {"get", "getattr", "getattrd", "hasattr"}
                \* A staticmethod or callable __get__ called directly is not bound to the descriptor.
                /\ p.get # "function" => p.op # "direct"}

VARIABLES program, outcome
vars == <<program, outcome>>

Pending == "pending"

Data(p) == "set" \in p.methods \/ "delete" \in p.methods
Has(p, m) == m \in p.methods
Dict(p) == IF p.dict THEN "{'x': 'inst'}" ELSE "{}"

Get(p) == CASE Data(p) /\ Has(p, "get") -> "get(a, A)"                 \* a data descriptor wins
            [] p.dict -> "'inst'"                                      \* then the instance dictionary
            [] Has(p, "get") -> "get(a, A)"
            [] OTHER -> "D"                                            \* no __get__: the descriptor itself

\* A read's __get__ that raises AttributeError: the read names the attribute,
\* unless the class's __getattr__ answers.
Read(p) == IF p.raises # "no" /\ Get(p) = "get(a, A)" THEN (IF p.raises = "fallback" THEN "'fallback'" ELSE "AttributeError x")
           ELSE Get(p)

Hashed(p) == IF p.spelling = "attr" THEN ""
             ELSE IF p.op = "metaget" /\ Data(p) /\ Has(p, "get") THEN " hashed once" ELSE " hashed twice"

Run(p) ==
    CASE p.op \in {"get", "getattr"} -> Read(p)
      [] p.op = "getattrd" -> IF Read(p) = "AttributeError x" THEN "'dflt'" ELSE Read(p)
      [] p.op = "hasattr" -> IF Read(p) = "AttributeError x" THEN "False" ELSE "True"
      [] p.op = "classget" -> (IF Has(p, "get") THEN "get(None, A)" ELSE "D") \o Hashed(p)
      [] p.op = "superget" -> IF Has(p, "get") THEN "get(a, A)" ELSE "D"
      [] p.op = "metaget" -> (CASE Data(p) /\ Has(p, "get") -> "get(A, M)"   \* the metaclass's data descriptor wins
                                [] p.dict -> "'cls'"                          \* then the class's own attribute
                                [] Has(p, "get") -> "get(A, M)"
                                [] OTHER -> "D") \o Hashed(p)
      [] p.op = "direct" -> IF Has(p, "get") THEN "get(a, None)" ELSE "AttributeError"
      [] p.op \in {"set", "objset"} -> CASE Has(p, "set") -> "set(a, 1) " \o Dict(p)
                           [] Data(p) -> "AttributeError " \o Dict(p)       \* __delete__ only: no __set__
                           [] OTHER -> "None {'x': 1}"
      [] p.op \in {"del", "objdel"} -> CASE Has(p, "delete") -> "delete(a) " \o Dict(p)
                           [] Data(p) -> "AttributeError " \o Dict(p)       \* __set__ only: no __delete__
                           [] p.dict -> "None {}"
                           [] OTHER -> "AttributeError {}"
      [] p.op = "classset" -> "None 1"                                 \* the class dictionary changes

Init == program \in Programs /\ outcome = Pending
Execute == outcome = Pending /\ outcome' = Run(program) /\ UNCHANGED program
Spec == Init /\ [][Execute]_vars

-----------------------------------------------------------------------------
Done == outcome # Pending

\* A data descriptor with __get__ overrides the instance dictionary.
DataOverrides == Done /\ program.op = "get" /\ program.raises = "no" /\ Data(program) /\ Has(program, "get") => outcome = "get(a, A)"

\* The instance dictionary overrides a non-data descriptor.
InstanceOverrides == Done /\ program.op = "get" /\ ~Data(program) /\ program.dict => outcome = "'inst'"
=============================================================================
