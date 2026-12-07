# spec: PLS-315 17.5
# description: After a lazy import of a dotted name, reading the package
# imports only the package; reading a package's lazy submodule imports it,
# and a from-import of a submodule still lazily pending imports it then,
# each body running once.
from harness import *
lazy import spec_lsf.inner.leaf
p = spec_lsf
assert_eq(p.log, ["spec_lsf"])
i = p.inner
assert_eq(p.log, ["spec_lsf", "inner", "leaf"])
assert_eq((i.leaf.x, i.leaf is p.inner.leaf), (3, True))
assert_eq(p.log, ["spec_lsf", "inner", "leaf"])
