# C API reference

The reference for [spy.h](../spy.h). `make check-api` checks that its code
blocks declare exactly what the header declares, each followed by its
description. The [manual](manual.md#34-c-api) explains how the pieces fit
together.

- [Conventions](#conventions)
- [Versions](#versions)
- [Types](#types)
- [Contexts](#contexts)
- [Evaluation](#evaluation)
- [Native functions](#native-functions)
- [Values](#values)
- [Errors](#errors)
- [Modules](#modules)
- [Host services](#host-services)
- [Policy](#policy)
- [Limits and collection](#limits-and-collection)

## Conventions

A SPYValue * a function returns is owned: the caller releases it with
spy_release. A SPYValue * passed in is borrowed: the callee retains what it
keeps. Strings passed in are copied. A function returning SPYValue * fails
with NULL, and one returning int fails with -1; either way the context's
error is set (Errors). Values belong to one context and never cross to
another. Exceptions to these rules are stated where they occur.

## Versions

```c
#define SPY_VERSION "0.10.2"
const char *spy_version(void);
```

The header's version. spy_version returns the library's, so a host can
detect a library built from a different header. The header and library are
compatible when both are 0.8.0 or later with the same major version, or,
before 0.8, the same minor version (docs/manual.md, 3.4.8 Stability).

## Types

```c
typedef struct SPYContext SPYContext;
typedef struct SPYValue SPYValue;
typedef enum {
    SPY_NONE = 0, SPY_BOOL = 1, SPY_INT = 2, SPY_FLOAT = 3, SPY_STRING = 4, SPY_LIST = 5, SPY_TUPLE = 6,
    SPY_DICT = 7, SPY_OBJECT = 15, SPY_SET = 17, SPY_COMPLEX = 26, SPY_BYTES = 27, SPY_FROZENSET = 35,
    SPY_BYTEARRAY = 36, SPY_FROZENDICT = 44
} SPYType;
```

Contexts and values are opaque. spy_type reports a value's kind: one of the
builtin data types a host converts by content, exactly that type (an
instance of a subclass is SPY_OBJECT), or SPY_OBJECT for any other value.
The numbers are the engine's own tags, and never change.

## Contexts

```c
SPYContext *spy_context_new(void);
```

A new, independent context, or NULL when memory runs out. Contexts share no
mutable state, so different threads may use different contexts; one context
is never entered by two threads at once.

```c
void spy_context_free(SPYContext *);
```

Free a context and every value it still holds. Release external values
first; using one afterwards is invalid.

```c
void spy_set_opaque(SPYContext *, void *);
void *spy_get_opaque(const SPYContext *);
```

A host pointer stored with the context, for callbacks such as a module's
init to find their host. The context never dereferences or frees it.

## Evaluation

```c
SPYValue *spy_eval(SPYContext *, const char *source, const char *filename);
int spy_exec(SPYContext *, const char *source, const char *filename);
```

Parse and run source, NUL-terminated encoded bytes (UTF-8 unless declared
otherwise), in the context's globals, which persist between calls. A new
evaluation clears the previous error. spy_eval returns the final
expression's value (or None); spy_exec returns 0. Parsing precedes
execution, and a runtime error does not undo earlier assignments. Do not
evaluate from a callback running on the same context.

```c
SPYValue *spy_eval_interactive(SPYContext *, const char *source, const char *filename);
```

As spy_eval, and display each expression in interactive input through the
output callback. Expressions inside functions and class bodies are not
displayed.

```c
void spy_set_optimize(SPYContext *, int level);
```

Optimization level, as python -O (1: no asserts, __debug__ is False) and -OO
(2: no docstrings either); compile(optimize=-1) uses it. Default 0.

```c
SPYValue *spy_get_global(SPYContext *, const char *);
int spy_set_global(SPYContext *, const char *, SPYValue *);
```

Read or bind a global; a missing name is a NameError.

## Native functions

```c
typedef SPYValue *(*SPYNative)(SPYContext *, size_t, SPYValue *const *, void *);
```

Arguments are borrowed. Return an owned value, or NULL with an error set.

```c
typedef SPYValue *(*SPYNativeKeywords)(SPYContext *, size_t, SPYValue *const *, SPYValue *, void *);
```

As SPYNative, with keyword arguments as a borrowed dict, or NULL when none.

```c
int spy_define(SPYContext *, const char *, SPYNative, void *);
```

Bind a builtin function as a global. data belongs to the host and is passed
to every call.

```c
SPYValue *spy_native(SPYContext *, const char *, SPYNativeKeywords, void *, void (*release)(void *));
```

A builtin function value. release, if given, runs on data when the value is
freed, including during spy_context_free, and when creation fails.

```c
SPYValue *spy_call(SPYContext *, SPYValue *, size_t, SPYValue *const *);
SPYValue *spy_call_keywords(SPYContext *, SPYValue *, size_t, SPYValue *const *, SPYValue *);
```

Call any callable with borrowed positional arguments and, for
spy_call_keywords, a dict of str keys or NULL.

```c
typedef SPYValue *(*SPYContinuation)(SPYContext *, SPYValue *result, SPYValue *state);
```

What a native function does after a call it made with spy_callk: result is
the call's value, owned, or NULL with its error set, and state the value
given to spy_callk, owned. Return as the native function would, which may be
another spy_callk.

```c
SPYValue *spy_callk(SPYContext *, SPYValue *callee, size_t argc, SPYValue *const *argv, SPYContinuation k, SPYValue *state);
```

Call callee with borrowed positional arguments, then k, as Lua's lua_callk;
a native function returns what spy_callk returns. Called by a native
function that a Python call invoked, or by its continuation, a Python callee
runs on the engine's machine, not under the native function's C frame, so it
can pause (SPY_LIMIT_PAUSE) and recurse to the recursion limit; k runs when
it returns or raises, but not when a limit, an interrupt or spy_context_free
stops it. Called anywhere else, spy_callk calls at once and returns what k
does. It takes state, which may be NULL: k does not see the native
function's arguments, so state keeps what k needs of them.

## Values

```c
SPYValue *spy_retain(SPYValue *);
void spy_release(SPYValue *);
SPYType spy_type(const SPYValue *);
```

Add or drop a reference; both accept NULL. spy_retain returns its argument.

```c
SPYValue *spy_none(SPYContext *);
SPYValue *spy_bool(SPYContext *, int);
SPYValue *spy_int(SPYContext *, int64_t);
SPYValue *spy_float(SPYContext *, double);
SPYValue *spy_string(SPYContext *, const char *, size_t);
SPYValue *spy_bytes(SPYContext *, const void *, size_t);
SPYValue *spy_list(SPYContext *);
SPYValue *spy_tuple(SPYContext *, size_t, SPYValue *const *);
SPYValue *spy_dict(SPYContext *);
```

Constructors. spy_string takes UTF-8 text and spy_bytes any bytes; both copy
them. spy_tuple retains its items.

```c
int spy_list_append(SPYContext *, SPYValue *, SPYValue *);
```

Append to a list (not a tuple), retaining the item.

```c
SPYValue *spy_get_item(SPYContext *, SPYValue *, SPYValue *);
int spy_set_item(SPYContext *, SPYValue *, SPYValue *, SPYValue *);
SPYValue *spy_get_attr(SPYContext *, SPYValue *, const char *);
int spy_set_attr(SPYContext *, SPYValue *, const char *, SPYValue *);
SPYValue *spy_iter(SPYContext *, SPYValue *);
SPYValue *spy_next(SPYContext *, SPYValue *);
```

Python subscription, attribute access and iteration. spy_next returns NULL
with no error set when the iterator is exhausted.

```c
int spy_as_int(SPYContext *, SPYValue *, int64_t *);
int spy_as_float(SPYContext *, SPYValue *, double *);
```

Read a number into *out, or fail with TypeError. spy_as_int raises
OverflowError for an integer outside int64_t rather than narrowing it.

```c
const char *spy_as_string(SPYContext *, SPYValue *, size_t *);
const unsigned char *spy_as_bytes(SPYContext *, SPYValue *, size_t *);
```

The text of a str (UTF-8) or the contents of a bytes, borrowed from the
value and valid while it lives; its length goes to the size_t pointer, which
may be NULL. NULL with TypeError for any other type.

```c
int spy_truth(SPYContext *, SPYValue *);
```

Python truth, through __bool__ and __len__: 1 or 0, or -1 when a method
fails.

```c
SPYValue *spy_repr(SPYContext *, SPYValue *);
SPYValue *spy_str(SPYContext *, SPYValue *);
```

repr() and str(), as an owned SPY_STRING.

## Errors

```c
const char *spy_error_type(const SPYContext *);
const char *spy_error_message(const SPYContext *);
const char *spy_error_filename(const SPYContext *);
size_t spy_error_line(const SPYContext *);
```

The pending error: its exception type name and message (empty strings when
none), and where it was raised. A raised exception's message is its str(),
taken when the call that raised it returns to the host; the raise itself
calls no `__str__`. The strings belong to the context and stay valid until
the error changes.

```c
const char *spy_error_display(SPYContext *);
void spy_clear_error(SPYContext *);
```

The error message as CPython's traceback module would display it, with its
keyword-typo suggestion for a generic SyntaxError. Valid until the next
call.

```c
SPYValue *spy_error(SPYContext *, const char *type, const char *message);
```

Set an error of the named exception type, unless one is pending; always
returns NULL.

```c
SPYValue *spy_raise(SPYContext *, SPYValue *);
```

Raise an exception instance or class (borrowed); always returns NULL.

```c
SPYValue *spy_error_value(SPYContext *);
```

The pending exception object (owned), or NULL when no error is set. The
error stays set.

## Modules

```c
typedef SPYValue *(*SPYModuleLoader)(SPYContext *, void *, const char *);
void spy_set_module_loader(SPYContext *, SPYModuleLoader, void *);
```

Return the module's source as an owned bytes value, or NULL if absent (or
with an error set, which fails the import). The runtime decodes encoding
declarations. For a module "pkg.mod", it probes "pkg.mod.__init__" (package)
first, then "pkg.mod", then "pkg.mod.__namespace__", where any non-NULL
result makes a namespace package (PEP 420) without source. The host controls
search paths and source storage.

```c
typedef int (*SPYModuleInit)(SPYContext *, SPYValue *);
int spy_new_module(SPYContext *, const char *, SPYModuleInit);
```

Register a module. It is found before the loader; its first import creates
the module object, with __name__, __package__, and __builtins__ set, and
calls init to fill it. Init returns 0, or -1 with an error set, which fails
the import. A package's init sets __path__; its submodules register under
dotted names. Registering a name again replaces its init. spy-std.c
registers the standard ones.

```c
int spy_init_primitives(SPYContext *, SPYValue *);
```

A module init that fills the module with engine primitives (the module
cache, frames, limits, the handled exception, collection, the weak table,
host output, the command line) for host modules written in Python. Programs
reach them only where the host registers it: spy_new_module(c, "_spy",
spy_init_primitives).

```c
int spy_exec_module(SPYContext *, SPYValue *, const char *source, const char *filename);
```

Execute source with a module's namespace as its globals.

## Host services

```c
typedef int (*SPYWrite)(SPYContext *, void *, const char *, size_t);
typedef int (*SPYFlush)(SPYContext *, void *);
void spy_set_output(SPYContext *, SPYWrite, SPYFlush, void *);
```

Text output (print and sys.stdout), as UTF-8 chunks, and its flush; both
receive the data pointer and return 0, or nonzero to fail with OSError
unless the callback set an error of its own. Without a write callback print
raises OSError; without a flush the output is unbuffered.

```c
void spy_set_error_output(SPYContext *, SPYWrite, SPYFlush, void *);
```

Output for error text (the standard layer's sys.stderr), with its flush;
shares the output callbacks until set.

```c
typedef SPYValue *(*SPYReadLine)(SPYContext *, void *);
void spy_set_input(SPYContext *, SPYReadLine, void *);
```

Return a line for input() as an owned str, with or without its line ending,
or NULL at the end of input (EOFError) or with an error set. Without a
reader, input() raises EOFError.

```c
int spy_set_argv(SPYContext *, size_t argc, const char *const *argv, size_t orig_argc, const char *const *orig_argv);
```

The program's command lines, which the standard layer gives Python as
sys.argv (the script's, argc strings) and sys.orig_argv (the whole one the
program was started with), decoded as UTF-8 with surrogateescape and copied.
Set them before sys is first imported; until then both are empty lists.
Returns 0, or -1 with MemoryError.

```c
enum { SPY_MOUNT_READ_ONLY = 1 };
int spy_mount(SPYContext *, const char *directory, const char *path, int flags);
```

open() reaches only host directories mounted with spy_mount, at an absolute
path (NULL: the directory's own resolved path); paths are resolved inside
the mount, so symbolic links cannot leave it. The first mount is the working
directory for relative paths. Without a mount nothing is readable.

## Policy

```c
typedef int (*SPYPolicy)(SPYContext *, void *, const char *event, SPYValue *args);
void spy_set_policy(SPYContext *, SPYPolicy, void *);
```

Asked before a sensitive action, with an event name and a tuple of its
arguments. The engine asks for "open" (file, mode), "import" (name, on the
module's first load), "exec" (the source string of exec, eval or compile)
and "input" (the prompt, if any); hosts ask for their own events with
spy_policy_check. Return 0 to allow; nonzero refuses with PermissionError,
unless the policy set an error of its own.

```c
int spy_policy_check(SPYContext *, const char *event, SPYValue *args);
```

Ask the policy about an event: 0 when allowed or no policy is set, or -1
with the error set.

## Limits and collection

```c
size_t spy_memory_used(const SPYContext *);
```

Bytes the engine holds now.

```c
typedef int (*SPYInterrupt)(void *);
void spy_set_interrupt(SPYContext *, SPYInterrupt, void *);
```

Polled at the first call, statement or native iteration after every 4096
steps, and inside long multiplication, division, integer formatting and
sorting; nonzero stops the context. It must not call into the engine.

```c
enum { SPY_STOP_STEPS = 1, SPY_STOP_MEMORY, SPY_STOP_INTERRUPT, SPY_STOP_OUTPUT };
```

Why the last outermost call stopped, or zero.

```c
enum { SPY_LIMIT_STEPS, SPY_LIMIT_MEMORY, SPY_LIMIT_OUTPUT, SPY_LIMIT_RECURSION, SPY_LIMIT_INT_DIGITS, SPY_LIMIT_STACK,
       SPY_LIMIT_COLLECTION, SPY_LIMIT_PAUSE };
int spy_set_limit(SPYContext *, int limit, size_t value);
size_t spy_get_limit(const SPYContext *, int limit);
int spy_stopped(const SPYContext *);
```

Every limit through one call. STEPS (for each outermost call,
docs/metering.md), MEMORY (bytes the engine may hold) and OUTPUT (bytes
written to the output and error streams by each outermost call; going over
stops it, as a spent budget does) take zero for unlimited. RECURSION (Python
call depth, above the current one) and INT_DIGITS (the int-str conversion
limit; 0 for unlimited, or at least 640) are the parameters sys can change
too. STACK is the bytes of C stack the engine may use (4 MiB by default),
for hosts running it on a smaller stack. COLLECTION (2000 by default) is how
many values that can form cycles the heap must gain, while the engine's
memory doubles, after one collection before the cycle collector runs again
at the next statement; zero leaves collection to spy_collect. Returns 0, or
-1 with ValueError for an unknown limit or a value out of range.

```c
size_t spy_steps_used(const SPYContext *);
```

Steps the running or last outermost call spent. Calls and native iteration
spend only while a limit, an interrupt or a trace is set.

```c
int spy_paused(const SPYContext *);
```

With PAUSE set to 1, a spent step budget or an interrupt pauses an outermost
spy_eval or spy_exec instead of stopping it, at its next step where only
Python frames run between it and the host (docs/metering.md 3.8): the call
returns NULL (spy_exec -1) without an error, and spy_paused tells why
(SPY_STOP_STEPS or SPY_STOP_INTERRUPT). A further budget spent before that
step stops the call, unless it is spent parsing or compiling source or
charging a body's length on entry, which pause after they finish. Other
calls may run while one is paused; they stop rather than pause.

```c
SPYValue *spy_resume(SPYContext *);
```

Run the paused call on with fresh budgets: its value, as spy_eval returns
it, or NULL with an error or paused again. Freeing the context stops a
paused call.

```c
size_t spy_collect(SPYContext *);
size_t spy_live_values(const SPYContext *);
```

Run the cycle collector and return how many unreachable values it freed;
count the values alive now.
