# Metering

Design for the budgets the engine itself enforces on a context: work, memory
and time. It is the first part of the [sandboxed runtime](../ROADMAP.md#sandboxed-runtime).
Section 1 describes what existed at 0.4.0; section 6 says which steps are
done since.

A budget answers one question for the host: will this call come back, and
how much will it have taken? It does not decide what code may reach, which
is the runtime policy's job.

## 1 Where it stands

`spy_set_step_limit` counts evaluated nodes and some native work. The
`spy-worker` process adds a memory limit by renaming the engine's `malloc`
family to a counting allocator at compile time, and the bindings enforce a
timeout by killing the worker. A probe against `libspy.a` (Apple M2, `-O2`,
step limit 1,000,000) shows what that leaves open:

| Program | Result |
| --- | --- |
| `while True: pass` | stopped |
| `x = sum(range(10**8))` | stopped: iterator steps are counted |
| `x = sorted(range(10**7))` | stopped |
| `s = 'a' * 10**8` | completes: 100 MB, no step counted |
| `x = [0] * 10**8` | completes: 800 MB, no step counted |
| `x = 7 ** 3000000` | completes after 0.95 s within the limit |

Four further problems:

- **Cost.** A context with any step limit leaves `tick`'s fast path, so
  every node goes through `tick_full`. A program of `fib(27)` and a
  3,000,000-iteration loop takes 0.091 s unlimited and 0.142 s with a
  limit it never reaches: 56% slower. A sandbox pays most.
- **Refill.** The count is reset only by `spy_eval` and `spy_exec`, not by
  `spy_call`. After an evaluation exhausts it, every `spy_call` fails at
  once; without one, a host can make 999 calls of `def g(): return 1`
  under a limit of 1,000 and then none.
- **Memory is outside the engine.** Only the worker counts memory, through
  a build-time rename that `tests/oom.c` repeats for another purpose. An
  embedder linking `libspy.a`, as the Rust and Go crates do, has no memory
  limit, and an exhausted allocation raises a `MemoryError` the program can
  catch and continue past.
- **A timeout loses the runtime.** The worker is killed, so every value and
  global in it is gone, and the host must start a new one.

What does work: exhausting the step limit is already sticky. Once the
count passes the limit every node fails, so an `except BaseException:`
handler or a `finally` body fails at its first statement and the program
cannot continue. The design below keeps that and makes it the rule for
every budget.

## 2 Goals

1. A host can bound the work, the memory and the time of every call into a
   context, and no program can lift or evade a bound.
2. A stop leaves the context usable: the next call runs normally.
3. A context without budgets runs as fast as before, and one with budgets
   within noise of it.
4. Every native operation whose work grows with its operands is metered;
   the test suite and the fuzzers find one that is not.

Out of scope: rolling back what a program did before it was stopped (that
is snapshots), the C stack (already bounded by the recursion limit and the
stack guard), and work done inside host functions, which is the host's.

## 3 Design

### 3.1 The stop rule

A context is *stopped* when a budget runs out or the host interrupts it.
While stopped, every step and every unit of native work fails with the
stop's exception, so no handler, `finally` body, `__exit__` or generator
cleanup runs past its first step, and native code that swallows an
exception (`hasattr`, a comparison inside a dictionary lookup) meets the
stop again at its next unit. Unwinding still builds the traceback; it
needs at most one entry per frame, bounded by the recursion limit.

The outermost call into the engine returns the error. The next outermost
call clears the stop and refills the budgets. An *outermost call* is a
call of `spy_eval`, `spy_eval_interactive`, `spy_exec`, `spy_exec_module`,
`spy_call` or `spy_call_keywords` made while no other is active; a host
function that calls back into the engine shares its caller's budget.
Other API functions that may run Python code through a special method,
such as `spy_repr`, spend what the last outermost call left. Inside the
engine, calls go through a private `call`, so a public function always
means the host.

Finalizers, weak-reference callbacks and generator cleanups that become
due while stopped stay queued and run at the first statement boundary of
the next outermost call, under its budget. They are not dropped and do not fail.

The host learns why a call failed from the context, not from the error
type: a program can raise `RuntimeError("execution step limit exceeded")`
itself.

### 3.2 Steps

A step is a unit of work with a bounded cost. The engine spends steps at
the points through which all unbounded work passes:

- one per Python function call, including calls made from native code
  (`__init__`, `sorted` keys, comparison callbacks), and one per 8 nodes
  of the body the frame runs: a module, class or function body;
- one per iteration of a `for` or `while` loop, per item of a
  comprehension or generator expression, and per item a native loop takes
  from an iterator;
- in native code, in proportion to what an operation produces or visits:
  one per 64 bytes, or 8 elements of an array of values or entries, a
  block of 64 such units or more grows by, one per mapping
  lookup of `str.translate`, one per 8 digits of float formatting, one
  per 64 elements, digits or
  bytes compared, searched, hashed or moved (per 16 entries for hash
  lookups), and for an algorithm worse than linear (multiplication,
  division, base conversion, substring search), one per 1024 digit
  products or bytes compared in its inner loop;
- in the parser, one per 64 bytes of source, so `exec` of a large string
  is metered like any other text.

Straight-line code runs at most once between two steps, so nodes are not
counted as they run; charging a body's length when its frame is entered
bounds a call of a long function or `exec` of a long code object. A step's
cost on the reference machine should stay under one microsecond: a budget
of 1,000,000 steps returns within about a second.

Allocation is where most native work shows: repetition, `join`,
`replace`, formatting widths, copies and shifts all produce what they
cost, so the allocator spends their steps (3.3) and none of them needs its
own. Operations that only read, comparisons, searches, hashing, and
predicates such as `isidentifier`, spend where they loop. Work of bounded
size, such as a comparison of two existing strings, may spend after the
fact; work that can grow faster than its operands spends before or during
it.

The count is one countdown in the context, `fuel`, spent through one
inline function, `spend`; an outermost call sets it to the limit, or to
`SIZE_MAX` without one. Calls and loop passes already test for a trace
function at the points where a step is spent. One flag, `watch`, set
while a trace or profile function or a step limit is present, replaces
those tests, so the step costs nothing without a limit. The step test
left `tick`, so a limited context runs on the same fast path as an
unlimited one, and a spent budget still fails every tick. The scattered
`c->step_limit && ++c->steps > c->step_limit` tests became `spend` calls,
and a bulk copy of a list or tuple spends its length at once.

The interrupt callback (3.4) is polled at calls and backward jumps: when `fuel` has fallen 4,096 steps
past the last poll, a Python call, an item a native loop takes from an
iterator, or the statement after a loop pass asks the host. A loop pass
only marks its frame not quiet, so the next `tick` takes its slow path
and polls there; `spend` keeps a slow path that always stops, which
compiles to a tail call. A version whose `spend` refilled the countdown
from a reserve and continued cost 0.1 to 0.4% of the instructions of
every benchmark program, as did a poll called from the loop pass itself;
the interrupt now costs no more than a step limit.

An algorithm worse than linear spends its steps before it runs, so the
countdown does not move while it works. Multiplication, division, integer
formatting and sorting poll the interrupt themselves, after every 2^22
operations of their inner loop. Division keeps one copy of its loop without
the poll, chosen when no interrupt is set. Parsing an integer from text
does not poll: every version cost the `bigint` program 0.06 to 0.35% of its
instructions. A power-of-two base, which no digit limit bounds, is the one
quadratic case an interrupt alone cannot stop partway.

### 3.3 Memory

The engine counts the bytes it holds and refuses an allocation that would
take the count past the limit, which stops the context with `MemoryError`.
Unlike steps, memory is a level, not a spending: it is not refilled per
call, and a call starting above the limit stops at its first allocation.

Every engine allocation goes through `mem_malloc`, `mem_realloc` and
`mem_free`, over one function, `mem_block`. A block carries a header
holding its size and its context, so a free needs neither. While watched,
a block of 4 KiB or more spends a step per 64 bytes it grows by; a smaller
one costs no more than the step that asked for it. An array of values or
dictionary entries, whose width follows the pointer's, spends instead per
8 elements, so a program spends the same steps on `wasm32` as on a 64-bit
machine; so do integers, whose header has one layout on every target.
Value pools are counted whole (16 KiB each) when taken from and returned
to the system, but spend no steps: their values are paid for by the
operations that make them, and a pool's share differs with the width of
a value. Memory that crosses the
host boundary stays on plain `malloc` and `free`: sources from the module
loader, lines from `input()`, and paths from `realpath`, which a mount
copies into engine memory.

The header costs glibc about 45 instructions an allocation, more than the
benchmark programs can absorb. As values already wait in spare lists,
blocks have room for a multiple of 16 bytes, and released blocks of up to
256 bytes wait in the context for the next allocation of their size, as
pymalloc keeps its small blocks; programs that allocate many small blocks
got faster, not slower. Waiting blocks are not counted as held.

While stopped, allocations are not refused: unwinding needs them and is
bounded, and native code cannot run on because every unit of its work
fails (3.1).

This removed the worker's renaming of `malloc`, `calloc`, `realloc`,
`free`, `realpath` and the pool functions, and its counting allocator: the
worker sets the limit through the API instead. `tests/oom.c` keeps its
renaming; it injects failures rather than counting.

### 3.4 Time

The engine reads no clock. The host installs an interrupt callback, which
the engine calls at the first call, statement or native iteration after
every 4,096 steps (3.2); a nonzero return stops the context. A single
native operation, such as one multiplication, does not poll; its steps
bound its time. A host reads its own clock there, so wall time, CPU time and a
cancel button are the same mechanism, and the engine stays free of clocks
and threads, as bare metal needs.

The worker uses it for the bindings' `timeout`: the operation stops, the
worker reports it, and the runtime stays usable. The worker's clock stops
while it waits for the parent, so host functions are not counted. Killing
the worker remains as the backstop for a worker that does not answer
within a grace period of one second, which only a single native operation
of that length, a metering bug or a hanging host function can cause.

### 3.5 Output

There is no output budget. Output already passes through the host's
`SPYWrite` callback, which can count bytes and refuse a write; it is
metered there, by the code that knows where the bytes go.

### 3.6 Interface

```c
/* STEPS: steps for each outermost call; MEMORY: bytes the engine may
 * hold; zero means unlimited. */
enum { SPY_LIMIT_STEPS, SPY_LIMIT_MEMORY, ... };
int spy_set_limit(SPYContext *, int limit, size_t value);
size_t spy_memory_used(const SPYContext *);
/* Polled after every 4096 steps; nonzero stops the context. */
typedef int (*SPYInterrupt)(void *);
void spy_set_interrupt(SPYContext *, SPYInterrupt, void *);
/* Why the last outermost call stopped, or zero. */
enum { SPY_STOP_STEPS = 1, SPY_STOP_MEMORY, SPY_STOP_INTERRUPT };
int spy_stopped(const SPYContext *);
/* Steps the running or last outermost call spent. */
size_t spy_steps_used(const SPYContext *);
```

The step limit keeps its meaning; its unit changes from nodes to steps.
Budgets are set only through the C API. No primitive in `_spy` reads or
changes them, since any program can import `_spy` where the standard
layer is registered.

The exception keeps today's classes: `RuntimeError` ("execution step limit
exceeded", "execution interrupted") and `MemoryError` ("memory limit
exceeded"), with the file and line of the step that stopped.

### 3.7 The standard

PLS-315 is not changed. A stop is the host ending an evaluation, as ending
the process would, not an operation of the language; conformance item 5
(storage exhaustion raises the specified exception) still holds for an
allocation the system refuses. The manual documents budgets with the rest
of the C API.

### 3.8 Pausing

A sandbox host that runs many programs in turn wants a spent budget to
suspend a program rather than end it. With `SPY_LIMIT_PAUSE` set to 1,
the first budget an outermost `spy_eval` or `spy_exec` spends, or the
first interrupt, makes a pause *due* instead of stopping the context, and
the budget is refilled. The call pauses at its next machine step before
running it, returning NULL (`spy_exec` -1) with no error set;
`spy_paused` tells why (`SPY_STOP_STEPS` or `SPY_STOP_INTERRUPT`).
`spy_resume` runs the call on from that step with fresh budgets and
returns what `spy_eval` would have, or pauses again. A budget spent while
a pause is due stops the call as without pausing, except in work bounded
by source text: parsing or compiling source, and charging a body's length
as its frame is entered (3.2), refill the budget each time they spend it,
so a long program, module, function or `exec` string pauses after that
work instead of stopping. An outermost call or a resume does at most two
budgets of work besides that.

A call can pause only where nothing but its machines holds its state.
These run as machines on the heap, in one native activation of
`run_machine`:

- calls of functions, bound methods and plain classes; classes with a
  Python `__new__`, also called with keywords or `*` and `**` arguments,
  by `map` or as a method a Python getter reads;
  the Python `__init__` of a
  subclass of a builtin type or of an exception, after its builtin
  `__new__`; those calls also as `type.__call__` bound to the class or
  given it first, the
  `super().__call__` of a metaclass's `__call__`; instances with a
  Python `__call__`, or with a builtin function as `__call__`, called as
  that builtin; Python
  decorators; a class statement's bases' `__mro_entries__`, its
  metaclass `__prepare__` and `__new__`, the Python `__setitem__` and
  `__getitem__` of the namespace `__prepare__` returned for the names
  the body binds itself before and after its statements, its
  `__setitem__` and `__delitem__` for the body's `def`, `class`,
  `type`, annotated assignment and `del` of a name, its `__getitem__`
  for the names the body loads, and the new class's
  `__set_name__` and `__init_subclass__` calls; the type parameters,
  generic base and alias that a generic `def` or `class` or a `type`
  statement makes; the `__getitem__` of a locals mapping for the names
  that code `exec` and `eval` run loads;
- `exec` and `eval` of source, also of interactive input (mode
  `'single'`) and the Python `sys.displayhook` its values go to, and the
  module of source an `import` statement runs;
- a loop's Python `__iter__` and `__next__`, or the `__getitem__` of a
  class without `__iter__`, also through `reversed`, the function of a
  `map` or `filter`, or of `iter(f, sentinel)` with the sentinel's
  `__eq__` and its reflected one, also through a `zip`, `map` or
  `enumerate`, it takes items from, these also for `next`, a `map`'s bound method or callable
  instance's `__call__` too, the generator that an `enumerate` or a
  `filter` takes items from, and the
  generators that a `zip` or a `map` without `strict` takes items from
  beside iterators over ranges and builtin values such as a `str`, `bytes` or
  `dict`, and the calls of the maps, and
  the Python `__next__` of the instances, that they and an `enumerate`
  take items from, for a loop, a consumer below or `next`, and the
  Python `__iter__` of the instances that creating a `zip`, `map`,
  `enumerate` or `filter` calls;
- the Python `__init__` of the exception class, and then of the cause's
  class, that a `raise` statement's call of the class runs, or a
  generator's `throw` of the class, also into a `yield from` of a builtin
  iterator, and the Python `__new__` either
  call runs, also when a raise calls the class again with the exception
  another class's `__new__` made, and the Python `__call__` of the
  class's metaclass that a `raise` statement calls in their place;
- the generator a `yield from` delegates to, or the coroutine an `await`
  awaits, and those it delegates to in turn, when a step above resumes
  the delegating generator, a generator in a `yield from` of a builtin
  iterator that such a step resumes, the Python function of a map that
  `yield from` takes, and the async generator whose `asend` or
  `__anext__` an `await` or `async for` awaits, or whose such awaitable
  `send` or `next` resumes, when it waits at a `yield` or has not
  started;
- generators, maps, and instances whose class has a Python `__iter__`,
  or a Python `__getitem__` and no `__iter__`, and no `__len__` or
  `__length_hint__`, and `reversed` iterators over an instance,
  consumed by `sum`, `any`, `all`, `min`, `max`, `list`, `tuple`,
  `set`, `frozenset`, `sorted`, `str.join`, `bytes.join`, `bytearray.join`, `list.extend`, `list.__init__` or a list's
  `+=`, `bytes`, `bytearray` or `bytearray.extend` (but an instance
  with `__index__`, `__buffer__` or, for `bytes`, `__bytes__`), or `dict`
  and `dict.update` (but an instance), the Python `__len__` of the
  instance that `list`, `sorted`, `list.extend`, `+=`, `bytes` and
  `bytearray.extend` ask for the length
  hint of an iterator or `reversed` iterator over it, and an instance's Python `keys`
  and `__getitem__`, and the generator its `keys` returns, that `dict`
  and `dict.update` merge it by as a mapping, the generators and such
  instances whose items a store to a slice of a list takes, also after
  its parts' Python `__index__`, the generators and such instances a target
  list unpacks, the generators, such instances and iterators over them,
  and the maps, filters, zips and enumerates above, that a list, tuple
  or set display stars or a call's starred argument takes, the instances
  with a Python `keys` that a dict display merges by it and their
  `__getitem__`, and those, without
  a `__contains__`, that an `in` or `not in` outside a comparison chain
  searches, after calling their `__iter__`, or by their `__getitem__`,
  and the Python `__eq__` of the items or of what it seeks, also the
  other's after a `NotImplemented`;
  generators resumed by
  `next` or by their `__next__` and `send` methods, or thrown into or
  closed at a `yield` by `throw` (with one argument, or a class, a value
  and a traceback or `None`) or `close`, also in a `yield from` of a
  builtin iterator, and the Python `throw` of an instance a `yield from`
  waits on, also one its Python `__getattr__` returns, that a throw's
  arguments reach as given, the Python `__init__` of a class thrown with
  a value at a `yield from` of an instance without `throw`, the Python
  `close` and `__init__` of a `GeneratorExit` class thrown with a value or
  a refused traceback, and the close of an `anext` await that such a
  throw into a coroutine makes, and
  coroutines resumed by `send`, also through their `__await__` wrapper,
  whose `__next__` and `next` of it send `None`;
- the key functions of `sorted`, `list.sort`, `min` and `max`, also
  bound methods, callable instances' `__call__` and classes' `__init__`,
  the Python method by which a builtin key such as `len` or `repr`
  converts an instance among a list's or tuple's items, or those a
  list or tuple iterator, a set, a frozenset, a dict or its keys view gives, and the items those with keywords take from generators and the other
  sources above,
  the Python `__lt__` comparisons of `sorted` and `list.sort`, `sorted`'s
  of a set, a dict, its keys or a list iterator too, also the
  `__eq__` and `__lt__` of the items of tuples they sort, the reflected
  method each calls after one of those returns `NotImplemented`, and the Python
  comparisons of `min`'s and `max`'s instance keys;
- the `__str__`, `__repr__`, `__format__`, `__len__`, `__int__`,
  `__float__`, `__bool__`, `__complex__`, `__bytes__`, `__hash__`, `__abs__`,
  `__round__`, `__reversed__` and `__next__` that `str`, `repr`, `format`, `len`,
  `int`, `float`, `bool`, `complex` and `bytes` of one argument, `hash`, `abs`,
  `round`, `reversed` and `next`, also with a default, call, on an instance
  (one of a builtin type's subclass when a Python class defines the method
  before the builtin type, or `__repr__` for `str` and an empty `format`
  spec when the builtin type defines no `__str__`) or on a class from its
  metaclass, the
  `__len__` that `reversed`
  calls on a sequence without `__reversed__`, the `__dir__` that `dir`
  calls and the generator it makes or returns, or such another iterator
  the machine takes, which `dir` lists and sorts, and the same methods of the items that a
  `map` of one of those functions takes, a tuple item's items'
  `__hash__` too, the `__bool__` or `__len__`
  that `filter` of `None` or `bool`, `any` and `all` test their items
  by, the Python method by which `filter` of another builtin such as
  `len` or `str` converts an instance it takes, the `__str__` and `__repr__` that `str` `%` calls on the arguments
  of `%s`, `%r` and `%a`, the `__int__`, `__index__` and `__float__` that
  `str`, `bytes` and `bytearray` `%` call for their numbers and `%c`, the `__repr__`
  and `__bytes__` that `bytes` and `bytearray` `%` call, and the items' `__repr__` of a list, tuple,
  dict or set argument and of those inside it, each after the conversions before it, the
  `__bool__` or `__len__` that `not`, `if`, `and` and `or` test, and that a test or a
  chain tests of a comparison's result, also of a
  builtin subclass's instance and of a class by its metaclass, the
  `__str__` of the instances that a call of `print` writes, each after
  the objects before it, the property getter, `__getattribute__` or
  `__getattr__` by which `print` reads its file's `write` and `flush`, and the items' `__repr__` in `repr`, `str`,
  `format` without a spec, `print` and f-string fields of a list,
  tuple, dict, frozendict, set or frozenset, also of one inside
  another, items of a builtin's subclass defining it before the builtin
  and classes by their metaclass too, the property getter, `__get__`, `__getattribute__` or
  `__getattr__` that `getattr` of two arguments, or of three when an
  `AttributeError` gives the default, calls, of an instance or of a
  class, and the
  `__setattr__`, property setter or `__set__` that `setattr` calls;
- a module's `__getattr__`, for an attribute read, `getattr` and
  `hasattr`;
- the `__annotate__` that the first read of a function's, class's or
  module's `__annotations__` calls, and the calls in its annotations;
- the `__eq__` of a dict or set key of a builtin type's subclass, in the
  lookups that call an instance key's;
- the `__eq__` of a stored dict or set key that a subscript, `in`, store,
  deletion or display of a builtin key calls;
- the `__next__` of an iterator instance that a `filter` takes its items
  from;
- the `keys` function that an instance holds itself, which `dict`,
  `dict.update` and `**` call to merge it;
- a key's `__hash__`, also of a builtin's subclass defining it, in dict
  and set displays, dict subscripts, stores
  and deletions, tests of a dict or set, and `dict.get`, `setdefault`
  and `pop` and `set.add`, `discard` and `remove`, and there the items'
  `__hash__` of a tuple key, in order, a nested tuple's first, as in `hash`
  of a tuple, and the items' `__hash__` that `set`, `frozenset`,
  `dict.fromkeys` and a set's `update` of a list or tuple, and a set
  display's starred list or tuple, call, a tuple element's items' too,
  and those `dict` and a dict's `update` call on the keys of the pairs
  of a list or tuple, or that a zip of lists or tuples gives to them or
  to those sets, of the pairs a consumed generator gives, and of a
  mapping's keys they merge,
  and the `__eq__` they then call on a present key of the same hash,
  the present key's first and then, on `NotImplemented`, the element's,
  or on the items of a tuple element and a present tuple, in order;
  the `__index__` of an
  instance indexing a `list`, `tuple`, `str`, `bytes`, `bytearray` or
  `range`, or of a slice's parts slicing one, in turn, or indexing a store to or a deletion from a `list`, also of a slice's
  parts, or repeating a `list`, `tuple`, `str`, `bytes` or `bytearray`, or converted by `hex`, `oct`, `bin`, `chr`, `bytes`, `bytearray`, `range` or a `list`'s `pop` and `insert`; a metaclass's `__instancecheck__` and `__subclasscheck__` in
  `isinstance` and `issubclass`, also of the classes of a tuple, of a nested one first, in turn, and
  the `__bool__` or `__len__` of their results; the metaclass `__getitem__` or
  `__class_getitem__` that subscripting a class calls;
- a descriptor's `__get__` and a class's own `__getattribute__`, and
  the class's `__getattr__` that an `AttributeError` from that
  `__getattribute__` calls in an attribute reference; the `__get__` of
  a class's descriptor, and the getter or `__get__` of its metaclass's
  property or descriptor, that a reference to a class's attribute
  calls, a metaclass's own `__getattribute__`, and the `__getattr__` of
  a class or metaclass that an `AttributeError` from any of them calls,
  the property getter or `__get__` that an attribute of a `super`
  object finds in a class after the start,
  also in `getattr` and `hasattr`; an
  attribute store's `__setattr__`, property setter or `__set__` in
  function code, and an attribute
  deletion's `__delattr__`, property deleter or `__delete__`;
- a dead instance's `__del__`, and the close of a dead generator or
  coroutine, or of an async generator without a finalizer hook,
  suspended at a `yield` or in a `yield from` or `await` of one, and of
  a generator or coroutine in a `yield from` of a builtin iterator or
  of an instance with a Python `close`; the async generator finalizer
  hook a dead one or its `__del__` gives it to, the *firstiter* hook its
  first `__anext__`, `asend`, `athrow` or `aclose` calls, also through the
  type, and the unraisable hook that reports an exception such a close, a
  `__del__` or a weakref callback raises;
- the `sys.breakpointhook` that `breakpoint` calls, and the `__str__` of
  the prompt `input` writes;
- a builtin that runs Python code, such as `list` of a generator,
  `repr` of an instance or a generator's `send`, called by `map`,
  `filter`, `next` of a map, or as the key of `sorted`, `list.sort`,
  `min` or `max`;
- property getters, also of a builtin's or an exception's subclass, and
  `__getattr__`, `__enter__`, `__exit__`, `__bool__`, unary and binary
  operator, comparison, `__getitem__`, `__setitem__`, `__delitem__`
  and `__contains__` methods of instances, also of a builtin's subclass
  defining them before the builtin, its reflected comparison also when the
  other operand is a value of the builtin, and of classes from their metaclass,
  where a step of their own reaches them, a builtin subclass's
  `__getitem__` and a dictionary
  subclass's `__missing__` for an absent `None`, `bool`, `int`, `float`
  or `str` key, or a tuple key that holds no instance, and the `__eq__` that `in` a list or tuple, or an
  iterator over one, calls on its items, of an instance, or of a builtin
  value after `None`, `bool`, `int`, `float`, `str`, `complex`, `bytes`,
  `bytearray` or `range` items, unless it is inside a
  comparison chain, the `__eq__` that `==` or `!=` of two lists or two
  tuples, also in a comparison chain, calls on their items, of an instance
  after identical items, equal `None`, `bool`, `int`, `float` or `str`
  ones, or pairs of such lists or tuples found equal so, pair after pair
  and inside such pairs, the `__eq__` that `==` or `!=` of two dicts
  calls on the values of their keys that are neither instances nor
  tuples, also of such dicts inside such lists, tuples or dicts and of
  such lists or tuples inside them, the `__eq__` that `==` or `!=` of two
  dicts, not inside such a list, tuple or dict, calls on keys of the same
  hash when a key is an instance with a Python `__eq__` or a tuple holding
  one, finding each in the other, and on those keys' values, the `__eq__` and then the ordering method, or
  its reflection, that `<`, `<=`, `>` or `>=` of two lists or two tuples,
  also in a comparison chain, calls on such items, the `__eq__` that `index`, `count` or `remove` of
  one item in a list or tuple, called as its method with that item alone,
  calls on its items, the `__lt__` or `__gt__`
  that `min` or `max` of a list's or tuple's items or of the arguments
  calls on them, also of an iterator over a list or tuple, a set, a dict
  or its keys or values, in such calls, and the reflected
  operator or comparison method of an
  instance on the right, called once the left operand, an `int`, `bool`,
  `float` or instance, declines, or first when the left operand is
  another builtin value of whose type the right operand's class is a
  subclass overriding the method, or, for a comparison, the left operand
  is `None`, a `str`, `bytes`, `tuple`, `list` or `dict`, or first when the right operand's class
  is a subclass of the left's, then, when that class has object's
  reflected comparison method, the left operand's method, and the same methods of `divmod` and of
  `pow` with no modulus or a `None` one, the `__add__` or `__radd__`
  that `sum` calls on a total or item that is an instance, the `__eq__`
  that a dict or set display, a dict's subscript, store or deletion, a
  frozendict's subscript, `in` of a dict, frozendict, set or
  frozenset, or `dict.get`, `setdefault` and `pop` and `set.add`,
  `discard` and `remove` of a key with a Python `__hash__` or of a tuple key, call on an instance key and each stored key of its hash,
  the stored key's first and then, on `NotImplemented`, the key's, and
  on the items of a tuple key and a stored tuple of its hash, in order,
  a nested tuple's first, the
  same `__eq__` that `|`, `&`, `-` or `^` of two sets or frozensets,
  their augmented assignment, or their comparison, also in a comparison
  chain, or a set's `union`, `intersection`, `difference`,
  `symmetric_difference`, their updates, `issubset`, `issuperset` or
  `isdisjoint` of another set, calls when one of their elements is such
  an instance, and
  the `__format__` that `str.format`, also called on `str` itself, and
  `str.format_map` of a dict call on each field's object, a nested
  spec's fields first, and the `__str__` and `__repr__` of a field's
  `!s`, `!r` or `!a` conversion, before its spec, nested or not, and its
  items' `__repr__` for a list, tuple, dict, set or frozenset field,
  also before a nested spec;
- the Python methods a `match` statement's patterns call, such as a
  value's `__eq__`, a sequence's `__len__`, a mapping's `get`, a class's
  `__instancecheck__` and an attribute's getter: the patterns are tried
  again after each call, each earlier call giving its logged result;
- list, set and dictionary comprehensions;
- class bodies that hold a call or a loop, also of a generic class, when
  the builtin `__build_class__` makes the class.

Every function and class body runs on the machine. The faster
steps, which evaluate an assignment of one operator, or arithmetic on
names and literals, whole, hand an operator, subscript, augmented
assignment, target list, deletion or f-string field that meets a special
method to that construct's own steps, so those methods are among the
calls above.

A call that native code makes runs in an activation of its own: a host
function's `spy_call` and the host's other entry points, such as
`spy_repr` or `spy_get_attr`, that reach Python methods (a host
function's `spy_callk` call runs on the machine and pauses). The engine counts
the activations and pauses only in the outermost one, so a pause due
inside native code waits until that code returns. Only host code opens
such an activation: `make test-nesting` fails when the engine's own C code
starts a machine inside another.

While a call is paused, other outermost calls run as usual and stop
rather than pause. Freeing the context stops a paused call: it unwinds
under the stop rule (3.1), running no handler or `finally` body.

`tests/api.c` pauses a program of calls, a generator, a class call and a
comprehension more than twenty times and checks its value; checks that
another call runs while it is paused, that a sort pauses in its key
calls, a class body inside its loop, and code inside operator, subscript, augmented assignment and f-string special
methods, that a pause
due inside a host function's call back waits for it,
within one further budget, that a host function's `spy_callk` call
pauses, in every call form and through a chained continuation, and that
an interrupt pauses
too; and frees a context with a call paused. `tests/tla/SpyPause.tla`
models the contract.

## 4 Bindings

The worker protocol gains no message; an error reply gains the stop
reason, `stop`, and `INIT` the `timeout` option. `step_limit` and
`memory_limit` map to the setters, and `timeout` to an interrupt callback
reading a monotonic clock. In the Python, Rust, JavaScript and Go packages
a stop raises the existing `Timeout` or `Error`, with the runtime still
open ([packaging/protocol.md](packaging/protocol.md) §10).

## 5 Evidence

- **C API tests** (`tests/api.c`), one group per budget: the program is
  stopped; `except BaseException` and `finally` bodies do not run; the next
  call succeeds; `spy_call` refills; a host function calling back shares
  the budget; `spy_stopped` is zero when the program raises the same
  exception itself; `spy_memory_used` returns to its baseline after a
  stopped program's values are collected; queued finalizers run in the
  next call.
- **Metering probe** (`tests/metering.c`): the table of section 1 grew
  into a list of adversarial programs, one or more for every family of
  native operation (repetition, `join`, search, `count`, `replace`,
  formatting widths, integer power, division and conversion, sorting,
  comparison and hashing of large containers, moving list elements, long
  bodies, `exec` of large source). Most repeat one operation forever; under
  a budget of 1,000,000 steps each must be stopped within its time, not
  completed or interrupted by its watchdog, an interrupt callback. The
  probe reports the three programs slowest per step, against the target
  of one microsecond: about 0.6 µs on the reference machine.
- **Fuzzing**: every target runs under a step limit that ends it far
  within libFuzzer's `-timeout=10`, which `make fuzz` no longer ignores, so
  any unmetered operation is a finding; each one becomes a probe program.
  The eval and compile targets also run under a memory limit.
- **Performance**: no benchmark program slower than before, with and
  without a limit, measured as every change is (`docs/optimization.md`).
  The 56% cost of a limit in section 1 should disappear.
- **Bindings**: the timeout tests check that the runtime survives a timeout.

## 6 Order of work

Each step is one commit that keeps every suite green.

1. Done: `spend` replaces the step count; outermost calls refill; the
   limit leaves `tick`. This fixed the refill bug and the 56% cost of a
   limit, with no benchmark program slower.
2. Done: the stop rule, with a stopped flag, `spy_stopped`, and finalizers
   queued while stopped.
3. Done: `mem_block` and the memory limit, with the worker's renaming
   removed; allocation spends steps, and native operations that only read
   spend where they loop, each family with its probe programs. Allocation
   came first since it meters most native work at once. Every benchmark
   program is as fast or faster.
4. Done: the interrupt callback, polled at calls, native iterations and
   statements after loop passes, and the metering probe in `make test`
   with an interrupt as its watchdog. An interrupt costs no more than a
   step limit.
5. Done: the worker's timeout uses the interrupt, error replies carry the
   stop reason, and the four packages keep a timed-out runtime open; the
   manual names what metering covers and what it does not.
6. Done: pausing (3.8), `spy_paused` and `spy_resume`, for calls whose
   frames are on the machine.

## 7 Borrowed

- QuickJS: `JS_SetMemoryLimit` and the malloc state counting every block,
  `JS_SetInterruptHandler` polled on a countdown, and uncatchable errors.
- Wasmtime: fuel, counted down inline and checked at function entries
  and loop headers.
- CPython: the eval breaker, one word tested on the hot path for all
  pending work.
