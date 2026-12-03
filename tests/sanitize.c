#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdlib.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <sanitizer/common_interface_defs.h>

#if defined(__has_attribute)
#if __has_attribute(disable_sanitizer_instrumentation)
#define UNINSTRUMENTED __attribute__((disable_sanitizer_instrumentation))
#endif
#endif
#ifndef UNINSTRUMENTED
#define UNINSTRUMENTED __attribute__((no_sanitize("address", "thread", "undefined")))
#endif

UNINSTRUMENTED static int worker(void) {
#ifdef __linux__
    static const char name[] = "/spy-worker";
    char path[4096];
    long n = syscall(SYS_readlinkat, AT_FDCWD, "/proc/self/exe", path, sizeof(path));
    long k = (long)sizeof(name) - 1;
    if (n < k) return 0;
    for (long i = 0; i < k; i++) if (path[n - k + i] != name[i]) return 0;
    return 1;
#else
    return 0;
#endif
}
#if defined(__aarch64__) && !defined(__clang__)
#define AFTER_RETURN "detect_stack_use_after_return=0"
#else
#define AFTER_RETURN "detect_stack_use_after_return=1"
#endif
const char *__asan_default_options(void) {
    return worker() ? AFTER_RETURN ":detect_leaks=0:handle_segv=0:allocator_may_return_null=1"
                    : AFTER_RETURN ":detect_leaks=1:handle_segv=0:allocator_may_return_null=1";
}
const char *__ubsan_default_options(void) { return "print_stacktrace=1:handle_segv=0"; }
const char *__msan_default_options(void) { return "handle_segv=0:allocator_may_return_null=1"; }

__attribute__((constructor)) static void report_to_file(void) {
    int fd = open(REPORT, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644);
    if (fd < 0) abort();
    __sanitizer_set_report_fd((void *)(long)fd);
}

#ifdef __linux__
UNINSTRUMENTED int sigaltstack(const stack_t *stack, stack_t *old) {
    if (!syscall(SYS_sigaltstack, stack, old)) return 0;
    if (errno != EPERM || stack || !old) return -1;
    *old = (stack_t){.ss_flags = SS_DISABLE};
    return 0;
}
#endif
