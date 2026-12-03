#include "spy-module.h"

SPY_MODULE int spy_init_silent(SPYContext *c, SPYValue *module) {
    (void)c; (void)module;
    return -1;
}
