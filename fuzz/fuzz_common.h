#ifndef FUZZ_COMMON_H
#define FUZZ_COMMON_H

#include <stddef.h>
#include <stdint.h>

#include "spy.h"

SPYContext *fuzz_context_new(void);
void fuzz_context_free(SPYContext *);
char *fuzz_source(const uint8_t *data, size_t size);

#endif
