#ifndef SPY_STD_H
#define SPY_STD_H

#include "spy.h"

#ifdef __cplusplus
extern "C" {
#endif

int spy_std_init_module(SPYContext *, const char *name);
int spy_std_init(SPYContext *);
int spy_std_report(SPYContext *);
int spy_std_load_native(SPYContext *, const char *name, const char *path);

#ifdef __cplusplus
}
#endif
#endif
