------------------------------ MODULE Buffers ------------------------------
(***************************************************************************)
(* Emulating buffer types, as The Python Language Reference specifies it   *)
(* (reference/datamodel.html#emulating-buffer-types): a class exports a    *)
(* buffer by defining __buffer__(flags), which must return a memoryview;   *)
(* memoryview(), bytes() and bytearray() then use it, and when the buffer  *)
(* is released (by release(), leaving a with block, or the view being      *)
(* destroyed, and by bytes() or bytearray() once it has copied)            *)
(* __release_buffer__ receives the view, an exception it raises reported   *)
(* as unraisable and not propagated; an object that exports no buffer      *)
(* is refused with TypeError; and while a view of a bytearray is           *)
(* unreleased the bytearray cannot be resized. A view released by Python   *)
(* code it runs is not touched after: an index or an item converted after  *)
(* the release fails with ValueError, and hash(m), while it hashes the     *)
(* exporter, and m.hex(sep), while it converts sep, keep m exported, so    *)
(* its release fails with BufferError.                                     *)
(*                                                                         *)
(* An export program defines class B whose __buffer__ logs "buffer" and    *)
(* its flags, 284, and returns memoryview(b"abc") or b"abc", or raises     *)
(* ValueError, with no __release_buffer__ or one that logs "release" and   *)
(* returns or then raises KeyError, or one taking no view, which raises    *)
(* TypeError before it runs;                                                *)
(* then takes bytes(B()), bytes(bytearray(B())), map(bytes, [B()])'s     *)
(* item or b"%b" % (B(),), or makes m =                                    *)
(* memoryview(B()) and reads bytes(m) inside `with m:`, before m.release() *)
(* or memoryview.release(m), or before del m, or before m, held in a      *)
(* cycle, is collected. A resize program appends to                        *)
(* a bytearray with a view that is unreleased or released; a plain program *)
(* takes memoryview(object()). A reenter program releases a view of a      *)
(* bytearray, and empties the bytearray, from the __index__ of the key of  *)
(* m[k] or of the item of m[0] = v, from the exporter's __hash__ during    *)
(* hash(m), or from the __len__ of sep during m.hex(sep). An index program *)
(* reads m[k] or stores m[k] = 66, k's __index__ logging "index" and       *)
(* returning 1, of a view of bytearray(b"ab") that is plain, released,     *)
(* read-only, of no dimension, or of shape (1, 2): a released view, one of *)
(* no dimension, a store into a read-only or two-dimensional view fail     *)
(* before the index; a two-dimensional item fails after it. A grid program *)
(* reads or stores m[a, b] of a (2, 2) view of bytearray(b"abcd"), a's and *)
(* b's __index__ logging their names, b returning 1 and a 0, or 5, out of  *)
(* bounds. A several program has exporters A of b"XY" and B of b"Q",      *)
(* whose __buffer__ and __release_buffer__ log "getA" and "relA" and loop: *)
(* b"zXYz".replace(A, B), b"-".join([A, B]) directly or by a starred call *)
(* of it in a Python function, b"-".join of a generator, an iterator or a  *)
(* dict of A and B, b"XYz".startswith((A, B)) or                           *)
(* startswith((B, A)), or                                                  *)
(* memoryview(b"XY") == A. A subclass program has                          *)
(* a subclass X of bytes or bytearray whose __buffer__ logs "get" and      *)
(* returns memoryview(b"BUF") and whose __release_buffer__ logs "rel", and *)
(* x = X(b"own"): it reads memoryview(x) inside `with`, b"a" + x,         *)
(* b"own" == x, x.decode(), b"-".join([x, x]) or int.from_bytes(x), or,  *)
(* its __buffer__ super()'s, bytes(x), then len(x) after an append for a  *)
(* bytearray or len(x + b"!") for bytes. The outcome is the log            *)
(* and the result or the exception. An item program stores into item 0 of *)
(* a view of format B, d or ? an instance whose Python __index__,          *)
(* __float__ or __bool__ logs its name and returns 7, 2.5 or True, or a    *)
(* bad 256, "x" or 1, and reads the item back. A needle program tests    *)
(* n in b"abcd" or bytearray(b"abcd"), n's __index__ logging "index" and  *)
(* raising, returning "x" or 98, its __buffer__ logging "get" and giving   *)
(* b"bc" or raising KeyError, its __release_buffer__ logging "rel". A     *)
(* hash program hashes v = memoryview(X(b"ab")) twice, by hash(v),         *)
(* v.__hash__(), a function's call of v.__hash__ passed to it, or a dict's *)
(* get, X a bytes subclass whose __hash__ logs "hash" and returns 7 or     *)
(* raises KeyError. A share program has a class S whose __buffer__ logs    *)
(* "get" and returns its own memoryview(b"abc") and whose                   *)
(* __release_buffer__ logs "rel": it makes m = memoryview(S()) and d, a     *)
(* slice, cast, toreadonly() or memoryview of m, lets one go then the       *)
(* other, by release() or del, logging "first" and "last" after each, and  *)
(* reads item 1 of the view __buffer__ returned.                            *)
(***************************************************************************)
EXTENDS Naturals, Sequences

Programs == [part : {"export"}, ret : {"view", "bytes", "raise"}, release : {"none", "logs", "fails", "unbindable"}, how : {"bytes", "bytearray", "map", "percent", "with", "release", "unbound", "del", "collect"}]
            \cup [part : {"resize"}, released : BOOLEAN]
            \cup [part : {"plain"}]
            \cup [part : {"reenter"}, during : {"index", "store", "hash", "hex"}]
            \cup [part : {"index"}, view : {"plain", "released", "readonly", "zero", "grid"}, store : BOOLEAN]
            \cup [part : {"grid"}, first : {"in", "out"}, store : BOOLEAN]
            \cup [part : {"several"}, op : {"replace", "join", "starred", "generator", "iterator", "dict", "first", "second", "compare"}]
            \cup [part : {"subclass"}, base : {"bytes", "bytearray"}, use : {"view", "concat", "compare", "decode", "twice", "from_bytes", "super"}]
            \cup [part : {"item"}, format : {"B", "d", "?"}, bad : BOOLEAN]
            \cup [part : {"needle"}, index : {"raise", "str", "byte"}, buffer : {"view", "raise"}, array : BOOLEAN]
            \cup [part : {"hash"}, exporter : {"int", "raise"}, call : {"hash", "method", "passed", "get"}]
            \cup [part : {"share"}, derive : {"slice", "cast", "readonly", "view"}, ends : {"release", "del"}, first : {"view", "derived"}]

VARIABLES program, outcome
vars == <<program, outcome>>

Pending == "pending"

Export(p) ==
    CASE p.ret = "bytes" -> "buffer 284 TypeError"             \* __buffer__ must return a memoryview
      [] p.ret = "raise" -> "buffer 284 ValueError"            \* its exception propagates, nothing exported
      [] OTHER -> "buffer 284 " \o (IF p.release \in {"logs", "fails"} THEN "release " ELSE "") \o "b'abc'"

\* Whether an item of view v, or a store into it, converts its index.
Indexes(v, store) == v \in IF store THEN {"plain"} ELSE {"plain", "readonly", "grid"}

Index(p) ==
    IF ~Indexes(p.view, p.store)
    THEN CASE p.view = "released" -> "ValueError"
           [] p.view = "grid" -> "NotImplementedError"
           [] OTHER -> "TypeError"
    ELSE "index " \o (CASE p.view = "grid" -> "NotImplementedError"
                        [] p.store -> "b'aB'"
                        [] OTHER -> "98")

\* A grid's key converts its items in order, each checked for its dimension before the next.
Grid(p) == IF p.first = "out" THEN "a IndexError" ELSE "a b " \o (IF p.store THEN "b'aBcd'" ELSE "98")

\* A join of A and B, given a list, by a starred call or from another iterable.
Joins == {"join", "starred", "generator", "iterator", "dict"}

\* Several buffers are all obtained, in the order read, before any is
\* released; startswith takes each choice in turn and stops at a match.
Several(p) == CASE p.op = "replace" -> "getA getB relA relB b'zQz'"
                [] p.op \in Joins -> "getA getB relA relB b'XY-Q'"
                [] p.op = "first" -> "getA relA True"
                [] p.op = "second" -> "getB relB getA relA True"
                [] p.op = "compare" -> "getA relA True"

\* A subclass's own __buffer__ exports its buffer; a bytes comparison and
\* bytes.decode read a bytes subclass's contents, and a join asks for each
\* item's buffer, the same object twice.
Subclass(p) == CASE p.use = "view" -> "get rel b'BUF'"
                 [] p.use = "concat" -> "get rel b'aBUF'"
                 [] p.use = "twice" -> "get get rel rel b'BUF-BUF'"
                 [] p.use = "from_bytes" -> "get rel 4347206"
                 \* super().__buffer__ exports the contents, released with the view.
                 [] p.use = "super" -> "b'own' 4"
                 [] p.base = "bytes" -> IF p.use = "compare" THEN "True" ELSE "'own'"
                 [] OTHER -> IF p.use = "compare" THEN "get rel False" ELSE "get rel 'BUF'"

\* An in takes an int's byte; any __index__ failure is discarded for the buffer.
Needle(p) == CASE p.index = "byte" -> "index True"
               [] p.buffer = "raise" -> "index get KeyError"
               [] OTHER -> "index get rel True"

\* A view hashes its exporter once, then keeps the hash of its bytes.
Hash(p) == IF p.exporter = "raise" THEN "hash KeyError"
           ELSE "hash " \o (IF p.call = "get" THEN "None None" ELSE "True True")

\* Views derived from a view share its export, ended once by the last of them;
\* the view __buffer__ returned is not released.
Share(p) == "get first rel last 98"

Run(p) == CASE p.part = "export" -> Export(p)
            [] p.part = "share" -> Share(p)
            [] p.part = "hash" -> Hash(p)
            [] p.part = "needle" -> Needle(p)
            [] p.part = "subclass" -> Subclass(p)
            [] p.part = "several" -> Several(p)
            [] p.part = "index" -> Index(p)
            [] p.part = "grid" -> Grid(p)
            [] p.part = "resize" -> IF p.released THEN "3" ELSE "BufferError"
            [] p.part = "plain" -> "TypeError"
            [] p.part = "reenter" -> IF p.during \in {"index", "store"} THEN "ValueError" ELSE "BufferError"
            \* The value converts once for the format; a bad number is invalid.
            [] p.part = "item" -> CASE p.format = "B" -> IF p.bad THEN "index ValueError" ELSE "index 7"
                                   [] p.format = "d" -> IF p.bad THEN "float TypeError" ELSE "float 2.5"
                                   [] OTHER -> IF p.bad THEN "bool TypeError" ELSE "bool True"

Init == program \in Programs /\ outcome = Pending
Execute == outcome = Pending /\ outcome' = Run(program) /\ UNCHANGED program
Spec == Init /\ [][Execute]_vars

-----------------------------------------------------------------------------
Done == outcome # Pending

\* A buffer obtained is released exactly once, however it is let go and
\* whether or not its __release_buffer__ raises; one that cannot bind
\* never runs, and the copy or release goes on as if it had raised.
ReleasedOnce == Done /\ program.part = "export" /\ program.ret = "view" /\ program.release \in {"logs", "fails"} =>
    outcome = "buffer 284 release b'abc'"
UnboundReleased == Done /\ program.part = "export" /\ program.ret = "view" /\ program.release = "unbindable" =>
    outcome = "buffer 284 b'abc'"

\* A buffer never obtained is never released.
UnexportedUnreleased == Done /\ program.part = "export" /\ program.ret # "view" =>
    outcome \in {"buffer 284 TypeError", "buffer 284 ValueError"}

\* A view released by the code it runs is neither read nor written after.
ReleasedUntouched == Done /\ program.part = "reenter" => outcome \in {"ValueError", "BufferError"}

\* A view checks what it can before an index's __index__ runs.
ChecksFirst == Done /\ program.part = "index" /\ program.view \in {"released", "zero"} => outcome \in {"ValueError", "TypeError"}

\* An operation reading several buffers releases none of them before it has them all.
HeldTogether == Done /\ program.part = "several" /\ program.op \in {"replace"} \cup Joins => outcome \in {"getA getB relA relB b'zQz'", "getA getB relA relB b'XY-Q'"}

\* Every buffer obtained is released, a choice's before the next is obtained.
ChoicesInTurn == Done /\ program.part = "several" /\ program.op = "second" => outcome = "getB relB getA relA True"

\* A bytes subclass's contents are what a bytes comparison and decode read.
ContentsRead == Done /\ program.part = "subclass" /\ program.base = "bytes" /\ program.use \in {"compare", "decode"} =>
    outcome \in {"True", "'own'"}

\* A join asks for the buffer of each item it reads, however often an object recurs.
EachAsked == Done /\ program.part = "subclass" /\ program.use = "twice" => outcome = "get get rel rel b'BUF-BUF'"

\* A needle whose __index__ fails is searched by its buffer, released after.
BufferNeedle == Done /\ program.part = "needle" /\ program.index # "byte" =>
    outcome \in {"index get rel True", "index get KeyError"}

\* The exporter's __hash__ runs once, however often the view is hashed.
HashedOnce == Done /\ program.part = "hash" => outcome \in {"hash True True", "hash None None", "hash KeyError"}

\* The exporter's __release_buffer__ runs once, after the last view sharing its export.
SharedOnce == Done /\ program.part = "share" => outcome = "get first rel last 98"

\* A dimension out of bounds stops the key before its next item's __index__.
DimensionsInOrder == Done /\ program.part = "grid" /\ program.first = "out" => outcome = "a IndexError"
=============================================================================
