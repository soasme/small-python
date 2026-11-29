---------------------------- MODULE Annotations ----------------------------
(***************************************************************************)
(* Annotations, as The Python Language Reference specifies them            *)
(* (reference/compound_stmts.html#annotations, reference/datamodel.html#   *)
(* annotations, reference/executionmodel.html#annotation-scopes, and       *)
(* reference/simple_stmts.html#annotated-assignment-statements):           *)
(* annotations of functions and classes are evaluated lazily, in an        *)
(* annotation scope, by the object's __annotate__ function when            *)
(* __annotations__ is first read (and the result is kept); __annotate__    *)
(* takes a format, supports VALUE (1), and raises NotImplementedError for  *)
(* FORWARDREF (3); a name that is still unbound raises NameError then, not *)
(* at definition; string annotations stay strings; annotations of local    *)
(* variables are never evaluated, and an annotation without a value binds  *)
(* nothing; class-scope names and enclosing locals are visible to the      *)
(* annotation scope; and __annotations__ and __annotate__ replace each     *)
(* other when assigned, while __annotate__ must be callable or None and    *)
(* cannot be deleted.                                                      *)
(*                                                                         *)
(* An evaluation program annotates a function parameter x, or a class      *)
(* attribute x with or without a value, or a local x with or without a     *)
(* value, by ANN: a name T bound after the definition, a name never bound, *)
(* or the string "T"; then reads __annotations__, calls __annotate__(1) or *)
(* __annotate__(3), reads the class attribute, or returns the local. A     *)
(* lazy program counts the evaluations after 0, 1, or 2 reads. A scope     *)
(* program annotates with a class-body name or an enclosing function's     *)
(* local. A replacement program assigns a function's or class's            *)
(* __annotations__ or __annotate__ (a function, or 5) or deletes           *)
(* __annotate__. An order program lists the names a class body, or a       *)
(* module body run with a mapping, stores: a class's __annotate_func__     *)
(* after its statements, a module's __annotate__ and then the set of its   *)
(* executed annotations before them, through a Python __setitem__, also    *)
(* with an annotation in a block and a del between. A partial program runs *)
(* a module that stops, or not, between two annotations: every module      *)
(* annotation is conditional, so only executed ones are reported. A calls  *)
(* program reads the __annotations__ of a function, a class, or a class    *)
(* with a metaclass, plain or with a Python __getattribute__ passing the   *)
(* read to type's (hooked), twice, its __annotate__ the compiler's, whose  *)
(* annotation calls a Python function, or one assigned that returns a dict *)
(* or a list, by the attribute, getattr(), or a staticmethod of it, which  *)
(* keeps the dict too. The outcome is the annotations, value, names, or    *)
(* exception, and for a calls program the calls made.                      *)
(* A star program annotates  *args: *E  on the line after the def's, with  *)
(* E unpacking to one, two, or no items, or an int: one item is the        *)
(* value, and the others raise at the def's line (the outcome's offset).   *)
(* A first program finds where the __annotate__ of a module, a class or a  *)
(* function, decorated or not, begins: its co_firstlineno and the line its *)
(* NotImplementedError is raised at, named as the module's first           *)
(* statement, the first decorator, or the class or def keyword.           *)
(***************************************************************************)
EXTENDS Naturals, Sequences

Anns == {"later", "never", "string"}
Programs == [part : {"function"}, ann : Anns, op : {"annotations", "format1", "format3"}]
            \cup [part : {"class"}, ann : Anns, value : BOOLEAN, op : {"annotations", "attr"}]
            \cup [part : {"local"}, ann : Anns, value : BOOLEAN]
            \cup [part : {"lazy"}, reads : 0..2]
            \cup [part : {"scope"}, where : {"class", "closure"}]
            \cup [part : {"replace"}, target : {"function", "class"}, op : {"annotations", "annotate", "bad", "delete"}]
            \cup [part : {"order"}, where : {"class", "module", "conditional"}]
            \cup [part : {"partial"}, stop : BOOLEAN]
            \cup [part : {"star"}, items : {"one", "two", "none", "int"}]
            \cup [part : {"first"}, owner : {"module", "class", "function"}, decorated : BOOLEAN]
            \cup [part : {"calls"}, owner : {"function", "class", "metaclassed", "hooked"}, annotate : {"compiled", "dict", "list"},
                  read : {"attribute", "getattr", "wrapper"}]

VARIABLES program, outcome
vars == <<program, outcome>>

Pending == "pending"

\* The annotations dict, rendered as name=value.
Evaluate(ann) == CASE ann = "later" -> "x=str" [] ann = "never" -> "NameError" [] ann = "string" -> "x='T'"

Run(p) ==
    CASE p.part = "function" -> IF p.op = "format3" THEN "NotImplementedError" ELSE Evaluate(p.ann)
      [] p.part = "class" -> IF p.op = "attr" THEN (IF p.value THEN "1" ELSE "AttributeError") ELSE Evaluate(p.ann)
      [] p.part = "local" -> IF p.value THEN "1" ELSE "UnboundLocalError"
      [] p.part = "lazy" -> IF p.reads = 0 THEN "0" ELSE "1"
      [] p.part = "scope" -> IF p.where = "class" THEN "x=int" ELSE "x=float"
      [] p.part = "replace" -> CASE p.op = "annotations" -> "None"          \* __annotate__ is dropped
                                 [] p.op = "annotate" -> "w=2"              \* the new function answers
                                 [] OTHER -> "TypeError"
      [] p.part = "order" -> IF p.where = "class" THEN "a,x,b,__annotate_func__,__static_attributes__,__classdictcell__"
                             ELSE "__annotate__,__conditional_annotations__,a,x,b"
      [] p.part = "partial" -> IF p.stop THEN "x=int" ELSE "x=int,y=str"
      \* A class begins at its first decorator, a function at its def.
      [] p.part = "first" -> CASE p.owner = "module" -> "statement statement"
                               [] p.owner = "class" /\ p.decorated -> "decorator decorator"
                               [] OTHER -> "keyword keyword"
      [] p.part = "star" -> CASE p.items = "one" -> "args=7"
                              [] p.items = "int" -> "TypeError 0"
                              [] OTHER -> "ValueError 0"
      \* The first read calls __annotate__ and keeps a dict; a list is
      \* TypeError at each read, so it is called twice.
      [] p.part = "calls" -> CASE p.annotate = "compiled" -> "x=str;1"
                               [] p.annotate = "dict" -> "w=1;1"
                               [] OTHER -> "TypeError;2"

Init == program \in Programs /\ outcome = Pending
Execute == outcome = Pending /\ outcome' = Run(program) /\ UNCHANGED program
Spec == Init /\ [][Execute]_vars

-----------------------------------------------------------------------------
Done == outcome # Pending

\* Defining never evaluates an annotation, so it never fails for one.
DefinitionNeverFails == Done /\ program.part \in {"local", "class"} /\ (program.part = "local" \/ program.op = "attr") =>
    outcome # "NameError"

\* A module that stops reports only the annotations it executed.
PartialExecuted == Done /\ program.part = "partial" /\ program.stop => outcome = "x=int"

\* A kept dict's annotations are evaluated once; a non-dict is never kept.
CalledOnceKept == Done /\ program.part = "calls" => (outcome = "TypeError;2" <=> program.annotate = "list")

\* An annotate function raises at the line it begins at.
RaisesAtFirstLine == Done /\ program.part = "first" =>
    \E w \in {"statement", "decorator", "keyword"} : outcome = w \o " " \o w

\* Annotations are evaluated at most once.
AtMostOnce == Done /\ program.part = "lazy" => outcome \in {"0", "1"}
=============================================================================
