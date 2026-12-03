#define main oom_main
#include "../tests/oom.c"
#undef main

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    static size_t from;
    int status;
    if (!from) { fail = 0; from = run("", "<empty>", &status); }
    if (size < 2) return 0;
    char *source = malloc(size - 1);
    if (!source) return 0;
    memcpy(source, data + 2, size - 2);
    source[size - 2] = 0;
    fail = 0;
    size_t total = run(source, "<fuzz>", &status);
    if (total > from) {
        fail = from + 1 + (data[0] | (size_t)(data[1] & 0x7f) << 8) % (total - from);
        lasting = data[1] >> 7;
        run(source, "<fuzz>", &status);
        lasting = 0;
    }
    free(source);
    return 0;
}
