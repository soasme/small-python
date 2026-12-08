--------------------------- MODULE SingleTrailing ---------------------------
(***************************************************************************)
(* A final line without a newline in interactive input (PLS-315 12.3 and  *)
(* 17.6.2): in mode "single" a final line of spaces and tabs is measured   *)
(* for indentation at any depth, and after other tokens it, or a final     *)
(* comment-only line, ends in an empty NEWLINE that cannot begin a         *)
(* statement. After a simple statement the rest may be such lines; inside  *)
(* a block the empty NEWLINE is "invalid syntax". Mode "exec" reads the    *)
(* same lines as blank.                                                    *)
(*                                                                         *)
(* A program is one statement, either "s" (log.append(1)) or "t" (if 1:)   *)
(* with up to two body lines log.append(2) indented by one space, then a   *)
(* tail: nothing, one or two spaces, a tab, or a comment, with no final   *)
(* newline. The outcome is the log or the error's class.                   *)
(***************************************************************************)
EXTENDS Naturals, Sequences

Tails == {"none", " ", "  ", "\t", "#"}
Programs == [mode : {"exec", "single"}, head : {"s", "t"}, body : 0..2, tail : Tails]

VARIABLES program, outcome
vars == <<program, outcome>>

Pending == <<"pending", <<>>>>

Col(t) == CASE t = " " -> 1 [] t = "  " -> 2 [] t = "\t" -> 8
Alt(t) == CASE t = " " -> 1 [] t = "  " -> 2 [] t = "\t" -> 1

\* The outcome without a tail: a block needs a body.
Plain(p) == IF p.head = "s" THEN <<"ok", <<1>>>>
            ELSE IF p.body = 0 THEN <<"IndentationError", <<>>>>
            ELSE <<"ok", [i \in 1..p.body |-> 2]>>

\* The tail in mode "single". After a simple statement anything blank may
\* follow. A comment does not indent, and its empty NEWLINE fails inside a
\* block. Spaces and tabs are measured against the stack <<0>> or <<0, 1>>.
Single(p) ==
    CASE p.tail = "none" \/ p.head = "s" -> Plain(p)
      [] p.tail = "#" /\ p.body = 0 -> <<"IndentationError", <<>>>>          \* expected an indented block
      [] p.tail = "#" -> <<"SyntaxError", <<>>>>                            \* the empty NEWLINE in the block
      [] p.body = 0 -> <<"SyntaxError", <<>>>>                              \* INDENT, then the empty NEWLINE
      [] Col(p.tail) = 1 -> <<"SyntaxError", <<>>>>                         \* same level, the empty NEWLINE
      [] Alt(p.tail) <= 1 -> <<"TabError", <<>>>>                           \* deeper by tabs only
      [] OTHER -> <<"IndentationError", <<>>>>                              \* an unexpected indent

Run(p) == IF p.mode = "exec" THEN Plain(p) ELSE Single(p)

Init == program \in Programs /\ outcome = Pending
Execute == outcome = Pending /\ outcome' = Run(program) /\ UNCHANGED program
Spec == Init /\ [][Execute]_vars

-----------------------------------------------------------------------------
Done == outcome # Pending

\* Mode "exec" never sees the tail.
ExecIgnoresTail == Done /\ program.mode = "exec" => outcome = Plain(program)

\* A simple statement accepts any blank tail.
SimpleAcceptsTail == Done /\ program.head = "s" => outcome = <<"ok", <<1>>>>

\* A tail never rescues a missing block.
TailNeverRescues == Done /\ Plain(program)[1] # "ok" => outcome[1] # "ok"
=============================================================================
