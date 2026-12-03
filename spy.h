#ifndef SPY_H
#define SPY_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif


#define SPY_VERSION "0.10.2"
const char *spy_version(void);

typedef struct SPYContext SPYContext;
typedef struct SPYValue SPYValue;
typedef enum {
    SPY_NONE = 0, SPY_BOOL = 1, SPY_INT = 2, SPY_FLOAT = 3, SPY_STRING = 4, SPY_LIST = 5, SPY_TUPLE = 6,
    SPY_DICT = 7, SPY_OBJECT = 15, SPY_SET = 17, SPY_COMPLEX = 26, SPY_BYTES = 27, SPY_FROZENSET = 35,
    SPY_BYTEARRAY = 36, SPY_FROZENDICT = 44
} SPYType;


SPYContext *spy_context_new(void);
void spy_context_free(SPYContext *);
void spy_set_opaque(SPYContext *, void *);
void *spy_get_opaque(const SPYContext *);


SPYValue *spy_eval(SPYContext *, const char *source, const char *filename);
int spy_exec(SPYContext *, const char *source, const char *filename);
SPYValue *spy_eval_interactive(SPYContext *, const char *source, const char *filename);
void spy_set_optimize(SPYContext *, int level);
SPYValue *spy_get_global(SPYContext *, const char *);
int spy_set_global(SPYContext *, const char *, SPYValue *);


typedef SPYValue *(*SPYNative)(SPYContext *, size_t, SPYValue *const *, void *);
typedef SPYValue *(*SPYNativeKeywords)(SPYContext *, size_t, SPYValue *const *, SPYValue *, void *);
int spy_define(SPYContext *, const char *, SPYNative, void *);
SPYValue *spy_native(SPYContext *, const char *, SPYNativeKeywords, void *, void (*release)(void *));
SPYValue *spy_call(SPYContext *, SPYValue *, size_t, SPYValue *const *);
SPYValue *spy_call_keywords(SPYContext *, SPYValue *, size_t, SPYValue *const *, SPYValue *);
typedef SPYValue *(*SPYContinuation)(SPYContext *, SPYValue *result, SPYValue *state);
SPYValue *spy_callk(SPYContext *, SPYValue *callee, size_t argc, SPYValue *const *argv, SPYContinuation k, SPYValue *state);


SPYValue *spy_retain(SPYValue *);
void spy_release(SPYValue *);
SPYType spy_type(const SPYValue *);
SPYValue *spy_none(SPYContext *);
SPYValue *spy_bool(SPYContext *, int);
SPYValue *spy_int(SPYContext *, int64_t);
SPYValue *spy_float(SPYContext *, double);
SPYValue *spy_string(SPYContext *, const char *, size_t);
SPYValue *spy_bytes(SPYContext *, const void *, size_t);
SPYValue *spy_list(SPYContext *);
SPYValue *spy_tuple(SPYContext *, size_t, SPYValue *const *);
SPYValue *spy_dict(SPYContext *);
int spy_list_append(SPYContext *, SPYValue *, SPYValue *);
SPYValue *spy_get_item(SPYContext *, SPYValue *, SPYValue *);
int spy_set_item(SPYContext *, SPYValue *, SPYValue *, SPYValue *);
SPYValue *spy_get_attr(SPYContext *, SPYValue *, const char *);
int spy_set_attr(SPYContext *, SPYValue *, const char *, SPYValue *);
SPYValue *spy_iter(SPYContext *, SPYValue *);
SPYValue *spy_next(SPYContext *, SPYValue *);
int spy_as_int(SPYContext *, SPYValue *, int64_t *);
int spy_as_float(SPYContext *, SPYValue *, double *);
const char *spy_as_string(SPYContext *, SPYValue *, size_t *);
const unsigned char *spy_as_bytes(SPYContext *, SPYValue *, size_t *);
int spy_truth(SPYContext *, SPYValue *);
SPYValue *spy_repr(SPYContext *, SPYValue *);
SPYValue *spy_str(SPYContext *, SPYValue *);


const char *spy_error_type(const SPYContext *);
const char *spy_error_message(const SPYContext *);
const char *spy_error_filename(const SPYContext *);
size_t spy_error_line(const SPYContext *);
const char *spy_error_display(SPYContext *);
void spy_clear_error(SPYContext *);
SPYValue *spy_error(SPYContext *, const char *type, const char *message);
SPYValue *spy_raise(SPYContext *, SPYValue *);
SPYValue *spy_error_value(SPYContext *);


typedef SPYValue *(*SPYModuleLoader)(SPYContext *, void *, const char *);
void spy_set_module_loader(SPYContext *, SPYModuleLoader, void *);
typedef int (*SPYModuleInit)(SPYContext *, SPYValue *);
int spy_new_module(SPYContext *, const char *, SPYModuleInit);
int spy_init_primitives(SPYContext *, SPYValue *);
int spy_exec_module(SPYContext *, SPYValue *, const char *source, const char *filename);


typedef int (*SPYWrite)(SPYContext *, void *, const char *, size_t);
typedef int (*SPYFlush)(SPYContext *, void *);
void spy_set_output(SPYContext *, SPYWrite, SPYFlush, void *);
void spy_set_error_output(SPYContext *, SPYWrite, SPYFlush, void *);
typedef SPYValue *(*SPYReadLine)(SPYContext *, void *);
void spy_set_input(SPYContext *, SPYReadLine, void *);
int spy_set_argv(SPYContext *, size_t argc, const char *const *argv, size_t orig_argc, const char *const *orig_argv);
enum { SPY_MOUNT_READ_ONLY = 1 };
int spy_mount(SPYContext *, const char *directory, const char *path, int flags);

typedef int (*SPYPolicy)(SPYContext *, void *, const char *event, SPYValue *args);
void spy_set_policy(SPYContext *, SPYPolicy, void *);
int spy_policy_check(SPYContext *, const char *event, SPYValue *args);


size_t spy_memory_used(const SPYContext *);
typedef int (*SPYInterrupt)(void *);
void spy_set_interrupt(SPYContext *, SPYInterrupt, void *);
enum { SPY_STOP_STEPS = 1, SPY_STOP_MEMORY, SPY_STOP_INTERRUPT, SPY_STOP_OUTPUT };
enum { SPY_LIMIT_STEPS, SPY_LIMIT_MEMORY, SPY_LIMIT_OUTPUT, SPY_LIMIT_RECURSION, SPY_LIMIT_INT_DIGITS, SPY_LIMIT_STACK,
       SPY_LIMIT_COLLECTION, SPY_LIMIT_PAUSE };
int spy_set_limit(SPYContext *, int limit, size_t value);
size_t spy_get_limit(const SPYContext *, int limit);
int spy_stopped(const SPYContext *);
size_t spy_steps_used(const SPYContext *);
int spy_paused(const SPYContext *);
SPYValue *spy_resume(SPYContext *);
size_t spy_collect(SPYContext *);
size_t spy_live_values(const SPYContext *);

#ifdef __cplusplus
}
#endif
#endif
