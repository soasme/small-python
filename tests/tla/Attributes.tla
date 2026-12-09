---------------------------- MODULE Attributes ----------------------------
(***************************************************************************)
(* Getting, setting, and deleting an instance attribute, as The Python     *)
(* Language Reference specifies it (reference/datamodel.html#customizing-  *)
(* attribute-access and #implementing-descriptors), for an object o of a   *)
(* class whose attribute a is                                              *)
(*                                                                         *)
(*     none       not defined                                              *)
(*     value      a = 'cls'                                                *)
(*     nondata    a descriptor with only __get__, returning 'nget'         *)
(*     data       a descriptor whose __get__ returns 'dget', whose         *)
(*                __set__ stores into o.__dict__, and whose __delete__     *)
(*                removes it from there                                    *)
(*     property   a property with only a getter, returning 'pget'          *)
(*     raising    a property with only a getter, raising AttributeError    *)
(*     subproperty, subraising   the same of a subclass of property       *)
(*     slot       __slots__ = ('a',)                                       *)
(*                                                                         *)
(* with no __getattr__, a function returning 'ga', or a property whose    *)
(* getter gives such a function (getattr none, function, descriptor),    *)
(* and with no Python                                                     *)
(* __getattribute__ (hook none), one passing the name to object's (pass), *)
(* or to super()'s (super), or one raising AttributeError (refuse), the  *)
(* first and last also as a descriptor whose Python __get__ binds them    *)
(* (bound, boundrefuse), or one that is the class's __getattr__ too,     *)
(* refusing its first call of a read and answering 'ga' to the second     *)
(* (twice, boundtwice: __getattr__ follows the hook even when it is the   *)
(* hook itself). The steps are o.a,                                        *)
(* o.a() (each value is callable, returning itself), o.a = v (v is 'v1'   *)
(* or 'v2'), and del o.a; `stored` is what o's                             *)
(* __dict__ or slot holds for a. Each is spelled with the attribute        *)
(* (spelling "attr") or by getattr, setattr and delattr given an instance  *)
(* n of a str subclass (spelling "named"), or of one with a Python        *)
(* __hash__ and __eq__ (spelling "hashed"), which answers alike: n itself  *)
(* is the name __getattribute__ and __getattr__ receive, the name of       *)
(* getattr's AttributeError, and the key o.__dict__ binds. When keyed,    *)
(* o's __dict__ holds, before any step, a key of a's hash that is not      *)
(* equal to it, which every search of the __dict__ compares by its Python  *)
(* __eq__ and which changes no result.                                     *)
(***************************************************************************)
EXTENDS Naturals, Sequences

Kinds == {"none", "value", "nondata", "data", "property", "raising", "subproperty", "subraising", "slot"}
\* A property, or an instance of a subclass, with only a getter.
Getters == {"property", "raising", "subproperty", "subraising"}
Values == {"v1", "v2"}
Missing == "missing"

Hooks == {"none", "pass", "super", "refuse", "bound", "boundrefuse", "twice", "boundtwice"}
\* The class's __getattr__: none, a function, or a property giving one.
Getattrs == {"none", "function", "descriptor"}

Spellings == {"attr", "named", "hashed"}

VARIABLES kind, getattr, hook, spelling, keyed, stored, op, result
vars == <<kind, getattr, hook, spelling, keyed, stored, op, result>>

DataDescriptor == kind \in {"data", "slot"} \cup Getters

\* o.a: a data descriptor wins over the instance, which wins over the rest
\* of the class; failing that, on a getter's AttributeError, or when the
\* class's __getattribute__ refuses, __getattr__.
Lookup ==
    CASE kind = "data" -> "dget"
      [] kind \in {"property", "subproperty"} -> "pget"
      [] kind \in {"raising", "subraising"} -> Missing
      [] stored # Missing -> stored
      [] kind = "nondata" -> "nget"
      [] kind = "value" -> "cls"
      [] OTHER -> Missing
Refuses == hook \in {"refuse", "boundrefuse"}
Twice == hook \in {"twice", "boundtwice"}
Read == IF Twice THEN "ga" ELSE IF ~Refuses /\ Lookup # Missing THEN Lookup ELSE IF getattr # "none" THEN "ga" ELSE "AttributeError"
Get == /\ op' = "get"
       /\ result' = Read
       /\ UNCHANGED <<kind, getattr, hook, spelling, keyed, stored>>

\* o.a(): the method call reads o.a as Get does, then calls what it read.
Call == /\ op' = "call"
        /\ result' = Read
        /\ UNCHANGED <<kind, getattr, hook, spelling, keyed, stored>>

\* o.a = v: a data descriptor's __set__, otherwise the instance's __dict__.
Set(v) == /\ op' = "set " \o v
          /\ IF kind \in Getters
             THEN result' = "AttributeError" /\ UNCHANGED stored
             ELSE result' = "ok" /\ stored' = v
          /\ UNCHANGED <<kind, getattr, hook, spelling, keyed>>

\* del o.a: a data descriptor's __delete__, otherwise the instance's own.
Del == /\ op' = "del"
       /\ CASE kind \in Getters -> result' = "AttributeError" /\ UNCHANGED stored
            [] kind = "data" -> result' = "ok" /\ stored' = Missing
            [] stored # Missing -> result' = "ok" /\ stored' = Missing
            [] OTHER -> result' = "AttributeError" /\ UNCHANGED stored
       /\ UNCHANGED <<kind, getattr, hook, spelling, keyed>>

Init == kind \in Kinds /\ getattr \in Getattrs /\ hook \in Hooks /\ spelling \in Spellings /\ keyed \in BOOLEAN /\ stored = Missing /\ op = "new" /\ result = "ok"
Next == Get \/ Call \/ Del \/ \E v \in Values : Set(v)
Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------
TypeOK == kind \in Kinds /\ getattr \in Getattrs /\ hook \in Hooks /\ spelling \in Spellings /\ keyed \in BOOLEAN /\ stored \in Values \cup {Missing}

\* A data descriptor's __get__ answers whatever the instance holds, unless
\* __getattribute__ refuses before it.
DescriptorWins == op = "get" /\ kind \in {"data", "property", "subproperty"} /\ ~Refuses /\ ~Twice => result \in {"dget", "pget"}

\* What is set is what is got, unless a data descriptor intervenes.
SetThenGet == [][(op = "set v1" \/ op = "set v2") /\ result = "ok" /\ ~(kind \in {"data"} \cup Getters) /\ ~Refuses /\ ~Twice /\ op' = "get"
                 => result' = stored]_vars

\* __getattr__ is only consulted when lookup fails, so o.a never fails with it.
GetattrFallback == op \in {"get", "call"} /\ getattr # "none" => result # "AttributeError"

\* A read-only property cannot change.
ReadOnly == kind \in Getters => stored = Missing
=============================================================================
