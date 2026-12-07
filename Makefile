CC = cc
AR = ar
CFLAGS = -O2 -std=c11 -Wall -Wextra -Wpedantic -Wimplicit-fallthrough
LDLIBS = -lm
CPYTHON = $(firstword $(wildcard tests/upstream/cpython-build/python.exe tests/upstream/cpython-build/python))
PYTHON = $(if $(CPYTHON),$(CPYTHON),python3)
SANITIZERS = address,undefined
PREFIX ?= /usr/local
DESTDIR ?=
OBJDIR = .obj

# Optional development/build settings, following the QuickJS Makefile style.
# CONFIG_LTO=y
# CONFIG_PGO=n
# CONFIG_WERROR=y
ifdef CONFIG_LTO
CFLAGS += -flto
LDFLAGS += -flto
endif
ifdef CONFIG_WERROR
CFLAGS += -Werror
endif
# The standard layer opens native modules with dlopen, which glibc before
# 2.34 keeps in libdl.
ifeq ($(shell uname -s),Linux)
LDLIBS += -ldl
endif

.PHONY: all test sanitize test-gc-stress test-nesting bench clean upstream test-cython cython-report cython-dynamic-report install docs oracle test-binding test-javascript wasm test-spec test-spec-oracle test-build test-build-oracle tla-tools test-tla test-tla-oracle tla-coverage libfuzzer fuzz fuzz-replay coverage test-rust rust-vendor test-go go-vendor test-java java-native test-dotnet dotnet-native
all: bin/spy bin/spyc spy-worker libspy.a libspy-std.a

bin/spy: $(OBJDIR)/cli.o $(OBJDIR)/spy-std.o $(OBJDIR)/spy.o
	mkdir -p bin
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

# The packages' worker (docs/packaging/protocol.md): spy-worker.c compiled
# once as the engine, once as the worker.
spy-worker: $(OBJDIR)/spy-worker.o $(OBJDIR)/spy-worker-engine.o
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

$(OBJDIR)/spy-worker.o: spy-worker.c spy.h spy-std.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

$(OBJDIR)/spy-worker-engine.o: spy-worker.c spy.c spy.h spy-std.c spy-std.h spy-std-modules.h spy-module.h spy-unicode.h spy-intrinsics.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CFLAGS) -DSPY_WORKER_ENGINE -c $< -o $@

# The JavaScript package's worker: the same file for wasm32-wasip1, built
# with wasi-sdk (https://github.com/WebAssembly/wasi-sdk).
WASI_SDK ?= /opt/wasi-sdk
WASM_CC = $(WASI_SDK)/bin/clang --target=wasm32-wasip1 --sysroot=$(WASI_SDK)/share/wasi-sysroot
WASM_CFLAGS = -O2 -std=c11 -Wall -Wextra -Wno-tautological-constant-out-of-range-compare -Wno-unused-function
WASM_LDFLAGS = -Wl,--import-memory -Wl,--initial-memory=16777216 -Wl,-z,stack-size=8388608
javascript/spy-worker.wasm: spy-worker.c spy.c spy.h spy-std.c spy-std.h spy-std-modules.h spy-module.h spy-unicode.h spy-intrinsics.h
	mkdir -p $(OBJDIR)/wasm
	$(WASM_CC) $(WASM_CFLAGS) -DSPY_WORKER_ENGINE -c spy-worker.c -o $(OBJDIR)/wasm/engine.o
	$(WASM_CC) $(WASM_CFLAGS) -c spy-worker.c -o $(OBJDIR)/wasm/worker.o
	$(WASM_CC) $(WASM_LDFLAGS) $(OBJDIR)/wasm/engine.o $(OBJDIR)/wasm/worker.o -lm -o $@
	mkdir -p javascript/licenses
	cp LICENSE javascript/LICENSE
	cp docs/licenses/python.txt docs/licenses/unicode.txt docs/licenses/quickjs.txt javascript/licenses/

wasm: javascript/spy-worker.wasm

# Each transport runs the whole suite (javascript/test/mode.js); "thread"
# needs WebAssembly JSPI, so older Node versions take JS_MODES="worker inbox".
JS_MODES ?= worker inbox thread
test-javascript: javascript/spy-worker.wasm
	cd javascript && for mode in $(JS_MODES); do echo "transport: $$mode"; SMALL_PYTHON_TEST_MODE=$$mode node --test test/*.test.js || exit 1; done

# spyc is a Python program, spyc/, with the C module spyc/_spyc.c. The
# previous release's spyc (tools/bootstrap.sh) writes it as C with its main,
# never spyc itself, and this build compiles that against this tree's
# engine, so spyc parses with the engine it ships with. It builds
# executables with this build's compiler and link flags, so a sanitizer or
# coverage build's spyc links its own libspy.a. SPYC_BOOTSTRAP names
# another spyc to build it with, as on a platform with no release.
SPYC_BOOTSTRAP ?= $(OBJDIR)/bootstrap/spyc
$(OBJDIR)/bootstrap/spyc: tools/bootstrap.sh
	sh tools/bootstrap.sh $(dir $@)

$(OBJDIR)/spyc-main.c: $(wildcard spyc/*.py) spyc/_spyc.c $(SPYC_BOOTSTRAP)
	mkdir -p $(dir $@)
	$(SPYC_BOOTSTRAP) -e -x _spy -o $@ -m spyc spyc/_spyc.c

bin/spyc: $(OBJDIR)/spyc-main.o $(OBJDIR)/spyc/_spyc.o libspy.a
	mkdir -p bin
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

$(OBJDIR)/spyc-main.o: $(OBJDIR)/spyc-main.c spy.h
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

$(OBJDIR)/spyc/_spyc.o: CPPFLAGS += -DCONFIG_CC='"$(CC) $(LDFLAGS)"' -DCONFIG_PREFIX='"$(PREFIX)"'
$(OBJDIR)/spyc/_spyc.o: spy-module.h
$(OBJDIR)/spyc-main.o $(OBJDIR)/spyc/_spyc.o: CPPFLAGS += -I.

libspy.a: $(OBJDIR)/spy.o
	$(AR) rcs $@ $^

# The standard layer (sys and native modules), separate from the core
# like quickjs-libc.
libspy-std.a: $(OBJDIR)/spy-std.o
	$(AR) rcs $@ $^

# The example native module (spy-module.h).
examples/fib.so: examples/fib.c spy-module.h spy.h
	$(CC) $(CFLAGS) -shared -fPIC -DSPY_SHARED_MODULE -I. $< -o $@

$(OBJDIR)/%.o: %.c spy.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

# The engine is profile-guided: spy.o is built instrumented at its own path
# (gcc names a profile after its object), the specification tests run on it,
# never bench/programs, and it is built again with their profile. Without
# python3 (or, with clang, llvm-profdata), or with CONFIG_PGO=n, it is built
# plain.
PGO = $(if $(filter Windows_NT,$(OS)),$(shell cygpath -m $(abspath $(OBJDIR))/pgo),$(abspath $(OBJDIR))/pgo)
LLVM_PROFDATA ?= $(or $(shell xcrun -f llvm-profdata 2>/dev/null || command -v llvm-profdata),llvm-profdata)
ifneq ($(findstring clang,$(shell $(CC) --version 2>/dev/null)),)
PGO_TOOLS = $(and $(shell command -v python3),$(shell command -v $(firstword $(LLVM_PROFDATA))))
PGO_GEN = -fprofile-instr-generate=$(PGO)/%4m.profraw
PGO_USE = -fprofile-instr-use=$(PGO)/spy.profdata
PGO_MERGE = $(LLVM_PROFDATA) merge -o $(OBJDIR)/pgo/spy.profdata $(OBJDIR)/pgo/*.profraw
else
PGO_TOOLS = $(shell command -v python3)
PGO_GEN = -fprofile-generate=$(PGO)
PGO_USE = -fprofile-use=$(PGO) -fprofile-partial-training
PGO_MERGE = true
endif
ifneq ($(if $(filter n,$(CONFIG_PGO)),,$(PGO_TOOLS)),)
$(OBJDIR)/spy.o: spy.c spy.h tests/run-spec.c host.h tests/spec_runner.py
	rm -rf $(OBJDIR)/pgo && mkdir -p $(OBJDIR)/pgo
	$(CC) $(CPPFLAGS) $(CFLAGS) $(PGO_GEN) -c spy.c -o $@
	$(CC) $(CFLAGS) $(LDFLAGS) $(PGO_GEN) tests/run-spec.c $@ $(LDLIBS) -o $(OBJDIR)/pgo/run-spec
	python3 tests/spec_runner.py $(OBJDIR)/pgo/run-spec > /dev/null
	$(PGO_MERGE)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(PGO_USE) -c spy.c -o $@
endif

$(OBJDIR)/cli.o $(OBJDIR)/run-cython.o $(OBJDIR)/tests/run-spec.o: host.h
$(OBJDIR)/spy.o $(OBJDIR)/tests/oom.o: spy-unicode.h spy-intrinsics.h
$(OBJDIR)/tests/oom.o: spy.c
$(OBJDIR)/spy-std.o $(OBJDIR)/cli.o $(OBJDIR)/run-cython.o $(OBJDIR)/tests/api.o $(OBJDIR)/tests/threads.o: spy-std.h
$(OBJDIR)/spy-std.o $(OBJDIR)/tests/oom.o: spy-std-modules.h spy-module.h
$(OBJDIR)/tests/oom.o: spy-std.c
$(OBJDIR)/tests/api.o: spy-module.h

tests/api: $(OBJDIR)/tests/api.o $(OBJDIR)/spy-std.o $(OBJDIR)/spy.o
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

# The metering probe: adversarial programs a step budget must stop.
tests/metering: $(OBJDIR)/tests/metering.o $(OBJDIR)/spy.o
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

# The conformance driver: the bare core, without the standard layer.
tests/run-spec: $(OBJDIR)/tests/run-spec.o $(OBJDIR)/spy.o
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

# Contexts on several threads at once, sharing nothing.
tests/threads: $(OBJDIR)/tests/threads.o $(OBJDIR)/spy-std.o $(OBJDIR)/spy.o
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -pthread -o $@

# Allocation failure: the engine compiled in, with a failing allocator.
tests/oom: $(OBJDIR)/tests/oom.o
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

bench/compiler: $(OBJDIR)/bench/compiler.o $(OBJDIR)/spy.o
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

run-cython: $(OBJDIR)/run-cython.o $(OBJDIR)/spy-std.o $(OBJDIR)/spy.o
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

upstream:
	$(PYTHON) tests/fetch_upstream.py cython cpython

test-cython: run-cython
	$(PYTHON) tests/run_cython.py

cython-report: run-cython
	$(PYTHON) tests/run_cython.py --report-only

cython-dynamic-report: run-cython
	$(if $(CPYTHON),$(CPYTHON),$(error Missing pinned CPython oracle; run make oracle)) tests/run_cython.py --dynamic --report tests/results/cython-dynamic.json --report-only

# CPython is an out-of-tree development oracle for validating spec tests and
# TLA replays; it is never linked into the engine or required by a test.
oracle:
	$(PYTHON) tests/fetch_upstream.py cpython
	mkdir -p tests/upstream/cpython-build
	cd tests/upstream/cpython-build && ../cpython/configure --without-ensurepip
	$(MAKE) -C tests/upstream/cpython-build -j4

# Language reference tests (PLS-315) on the bare core; they need no other implementation.
test-spec: tests/run-spec
	python3 tests/spec_coverage.py
	python3 tests/spec_runner.py tests/run-spec --strict

# The same tests validated against the pinned CPython oracle as well.
test-spec-oracle: tests/run-spec
	$(if $(CPYTHON),$(CPYTHON),$(error Missing pinned CPython oracle; run make oracle)) tests/spec_runner.py tests/run-spec --strict --oracle $(CPYTHON)

# The bundler tests (docs/build.md 10.2). The bundler is not written yet, so
# these fail. test-build-oracle also runs each test unbundled on the pinned
# CPython; tests/build_runner.py --oracle-only runs that phase alone.
test-build: bin/spyc libspy.a libspy-std.a
	LDFLAGS='$(LDFLAGS)' python3 tests/build_runner.py bin/spyc

test-build-oracle: bin/spyc libspy.a libspy-std.a
	$(if $(CPYTHON),$(CPYTHON),$(error Missing pinned CPython oracle; run make oracle)) tests/build_runner.py bin/spyc --oracle $(CPYTHON)

# TLA+ tools 1.7.4 (TLC 2.19), pinned by checksum; TLC needs a Java runtime.
TLA_JAR = $(OBJDIR)/tla/tla2tools.jar
TLA_URL = https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar
TLA_SHA256 = 936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88
JAVA ?= java
# manyan (github.com/soasme/manyan) reads TLC's models and options and
# finds the same states, faster; it is used when installed, TLC otherwise.
MANYAN ?= $(shell command -v manyan 2>/dev/null)
TLA_CHECKER = $(if $(MANYAN),--manyan $(MANYAN),--java $(JAVA) --jar $(abspath $(TLA_JAR)))

tla-tools: $(TLA_JAR)
$(TLA_JAR):
	mkdir -p $(dir $@)
	curl -fsSL -o $@.tmp $(TLA_URL)
	echo "$(TLA_SHA256)  $@.tmp" | shasum -a 256 -c -
	mv $@.tmp $@

test-tla: tests/run-spec $(if $(MANYAN),,$(TLA_JAR)) tla-coverage
	python3 tests/tla_check.py tests/run-spec $(TLA_CHECKER)

# The replays validated against the pinned CPython oracle as well.
test-tla-oracle: tests/run-spec $(if $(MANYAN),,$(TLA_JAR)) tla-coverage
	$(if $(CPYTHON),$(CPYTHON),$(error Missing pinned CPython oracle; run make oracle)) tests/tla_check.py tests/run-spec $(TLA_CHECKER) --oracle $(CPYTHON)

# Every section of docs/standards/3_15.md is mapped to the models covering it
# (tests/tla/coverage.txt) or to a stated exclusion; a TODO entry fails.
tla-coverage:
	python3 tests/tla_coverage.py

install: all
	install -d "$(DESTDIR)$(PREFIX)/bin" "$(DESTDIR)$(PREFIX)/include" "$(DESTDIR)$(PREFIX)/lib" "$(DESTDIR)$(PREFIX)/share/doc/smallpython/standards" "$(DESTDIR)$(PREFIX)/share/doc/smallpython/testing"
	install -m755 bin/spy bin/spyc spy-worker "$(DESTDIR)$(PREFIX)/bin"
	install -m644 spy.h spy-std.h spy-module.h "$(DESTDIR)$(PREFIX)/include"
	install -m644 libspy.a libspy-std.a "$(DESTDIR)$(PREFIX)/lib"
	install -m644 docs/manual.md docs/api.md "$(DESTDIR)$(PREFIX)/share/doc/smallpython"
	install -m644 docs/standards/3_15.md "$(DESTDIR)$(PREFIX)/share/doc/smallpython/standards"
	install -m644 docs/testing/cython.md "$(DESTDIR)$(PREFIX)/share/doc/smallpython/testing"
	install -d "$(DESTDIR)$(PREFIX)/share/doc/smallpython/licenses"
	install -m644 docs/licenses/unicode.txt docs/licenses/python.txt docs/licenses/quickjs.txt "$(DESTDIR)$(PREFIX)/share/doc/smallpython/licenses"

docs:
	$(PYTHON) tools/check_docs.py

.PHONY: unicode-data check-unicode test-unicode intrinsics check-intrinsics module-header check-api
module-header:
	$(PYTHON) tools/api.py

check-api: libspy.a
	CC='$(CC)' $(PYTHON) tools/api.py --check libspy.a

# The intrinsics header is checked in; regenerate it after editing intrinsics.py.
intrinsics:
	$(PYTHON) tools/build_intrinsics.py

check-intrinsics:
	$(PYTHON) tools/build_intrinsics.py --check

unicode-data:
	$(if $(CPYTHON),$(CPYTHON),$(error Missing pinned CPython oracle; run make oracle)) tools/build_unicode.py

check-unicode:
	$(if $(CPYTHON),$(CPYTHON),$(error Missing pinned CPython oracle; run make oracle)) tools/build_unicode.py --check

test-unicode: bin/spy check-unicode
	$(CPYTHON) tests/unicode.py ./bin/spy

test: all tests/api tests/oom tests/threads tests/metering tests/run-spec run-cython examples/fib.so check-intrinsics check-api
	./tests/api examples/fib.so
	./tests/metering
	./tests/oom --native examples/fib.so
	./tests/threads examples/fib.so
	python3 tests/spec_coverage.py
	python3 tests/spec_runner.py tests/run-spec --strict
	$(PYTHON) tests/files.py ./bin/spy
	$(PYTHON) tests/std.py ./bin/spy
	CC='$(CC)' CFLAGS='$(CFLAGS)' LDFLAGS='$(LDFLAGS)' $(PYTHON) tests/native.py ./bin/spy
	CFLAGS='$(CFLAGS)' LDFLAGS='$(LDFLAGS)' $(PYTHON) tests/executable.py
	$(PYTHON) tests/commands.py
	LDFLAGS='$(LDFLAGS)' python3 tests/build_runner.py bin/spyc

# The CPython binding (python/, the small-python package) builds with setuptools into .obj/binding.
test-binding: spy-worker
	mkdir -p $(OBJDIR)/binding
	cp -R python/src/small_python $(OBJDIR)/binding/
	cp spy-worker $(OBJDIR)/binding/small_python/
	PYTHONPATH=$(OBJDIR)/binding python3 -m unittest discover -s python/tests

# The Rust crates (rust/, docs/packaging/rust.md) compile the engine with cc themselves;
# examples/jsonify is a Rust module that spyc links into a program instead.
test-rust: examples/fib.so
	cd rust && cargo test --workspace --all-features
	cd examples/todo && cargo test
	$(MAKE) -C examples/jsonify test

# A published small-python-src carries the sources and licenses in csrc/.
RUST_CSRC = rust/small-python-src/csrc
rust-vendor:
	mkdir -p $(RUST_CSRC)/licenses
	cp spy.c spy.h spy-std.c spy-std.h spy-std-modules.h spy-module.h spy-intrinsics.h spy-unicode.h spy-worker.c $(RUST_CSRC)/
	cp LICENSE docs/licenses/python.txt docs/licenses/unicode.txt $(RUST_CSRC)/licenses/

# The Go module (go/, docs/packaging/go.md): cgo compiles the engine copied
# into go/spy, which the go/v* release tags commit.
GO_SPY = go/spy
GO_SOURCES = spy.c spy.h spy-std.c spy-std.h spy-std-modules.h spy-module.h spy-intrinsics.h spy-unicode.h
go-vendor: $(addprefix $(GO_SPY)/,$(GO_SOURCES)) go/LICENSE go/licenses/python.txt go/licenses/unicode.txt
$(GO_SPY)/%: %
	cp $< $@
go/LICENSE: LICENSE
	cp $< $@
go/licenses/%: docs/licenses/%
	mkdir -p go/licenses
	cp $< $@

test-go: go-vendor spy-worker examples/fib.so
	cd go && go vet ./... && go test ./...

# The Java artifacts (java/, docs/packaging/java.md). Each jar carries its
# native files under native/<platform>/: the JNI library, the engine with
# spy-jni.c, and the worker. java-native builds them for this platform.
JAVA_HOME ?= $(shell java -XshowSettings:properties -version 2>&1 | sed -n 's/^ *java.home = //p')
JAVA_OS := $(shell uname -s | sed -e 's/^Darwin$$/macos/' -e 's/^Linux$$/linux/' -e 's/^MINGW.*/windows/')
JAVA_ARCH := $(shell uname -m | sed -e 's/^aarch64$$/arm64/' -e 's/^amd64$$/x86_64/')
JNI_OS = $(if $(filter macos,$(JAVA_OS)),darwin,$(if $(filter windows,$(JAVA_OS)),win32,$(JAVA_OS)))
JNI_LIBRARY = $(if $(filter macos,$(JAVA_OS)),libspyjni.dylib,$(if $(filter windows,$(JAVA_OS)),spyjni.dll,libspyjni.so))
JAVA_EXE = $(if $(filter windows,$(JAVA_OS)),.exe)
JAVA_NATIVE = native/$(JAVA_OS)-$(JAVA_ARCH)
JNI_LDFLAGS ?=
java/small-python/$(JAVA_NATIVE)/$(JNI_LIBRARY): java/small-python/src/main/c/spy-jni.c spy.c spy.h spy-std.c spy-std.h spy-std-modules.h spy-module.h spy-unicode.h spy-intrinsics.h
	mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -fPIC -shared -I. -I"$(JAVA_HOME)/include" -I"$(JAVA_HOME)/include/$(JNI_OS)" $(filter %.c,$^) $(JNI_LDFLAGS) $(LDLIBS) -o $@
java/small-python-worker/$(JAVA_NATIVE)/spy-worker$(JAVA_EXE): spy-worker
	mkdir -p $(dir $@)
	cp spy-worker$(JAVA_EXE) $@
java/licenses/%: docs/licenses/%
	mkdir -p java/licenses
	cp $< $@
java/licenses/LICENSE: LICENSE
	mkdir -p java/licenses
	cp $< $@
java-native: java/small-python/$(JAVA_NATIVE)/$(JNI_LIBRARY) java/small-python-worker/$(JAVA_NATIVE)/spy-worker$(JAVA_EXE) java/licenses/LICENSE java/licenses/python.txt java/licenses/unicode.txt

test-java: java-native examples/fib.so
	cd java && mvn -B -q verify

# The NuGet packages (dotnet/, docs/packaging/dotnet.md). Each carries its
# native files under runtimes/<rid>/native/: the engine as a shared library
# for SmallPython, and the worker for SmallPython.Worker. dotnet-native
# builds them for this platform.
DOTNET_RID = $(subst macos,osx,$(subst windows,win,$(JAVA_OS)))-$(subst x86_64,x64,$(JAVA_ARCH))
DOTNET_NATIVE = runtimes/$(DOTNET_RID)/native
DOTNET_LIBRARY = $(if $(filter macos,$(JAVA_OS)),libspy.dylib,$(if $(filter windows,$(JAVA_OS)),spy.dll,libspy.so))
DOTNET_LDFLAGS ?=
dotnet/SmallPython/$(DOTNET_NATIVE)/$(DOTNET_LIBRARY): spy.c spy.h spy-std.c spy-std.h spy-std-modules.h spy-module.h spy-unicode.h spy-intrinsics.h
	mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -fPIC -shared -I. $(filter %.c,$^) $(DOTNET_LDFLAGS) $(LDLIBS) -o $@
dotnet/SmallPython.Worker/$(DOTNET_NATIVE)/spy-worker$(JAVA_EXE): spy-worker
	mkdir -p $(dir $@)
	cp spy-worker$(JAVA_EXE) $@
dotnet/licenses/%: docs/licenses/%
	mkdir -p dotnet/licenses
	cp $< $@
dotnet/licenses/LICENSE: LICENSE
	mkdir -p dotnet/licenses
	cp $< $@
dotnet-native: dotnet/SmallPython/$(DOTNET_NATIVE)/$(DOTNET_LIBRARY) dotnet/SmallPython.Worker/$(DOTNET_NATIVE)/spy-worker$(JAVA_EXE) dotnet/licenses/LICENSE dotnet/licenses/python.txt dotnet/licenses/unicode.txt

test-dotnet: dotnet-native examples/fib.so
	cd dotnet && dotnet test tests/SmallPython.Tests && dotnet test tests/SmallPython.Worker.Tests

# libFuzzer targets, as QuickJS's fuzz/: run them as described in fuzz/README.
# Apple clang lacks libFuzzer; on macOS use FUZZ_CC=$$(brew --prefix llvm)/bin/clang.
FUZZ_CC ?= clang
FUZZ_CFLAGS = -O1 -g -std=c11 -I. -fno-omit-frame-pointer -fsanitize=fuzzer-no-link,address,undefined -fno-sanitize-recover=all
LIB_FUZZING_ENGINE ?= -fsanitize=fuzzer,address,undefined
FUZZ_OBJS = $(OBJDIR)/fuzz/spy.o $(OBJDIR)/fuzz/spy-std.o $(OBJDIR)/fuzz/fuzz_common.o
FUZZERS = fuzz/fuzz_eval fuzz/fuzz_compile fuzz/fuzz_spyc fuzz/fuzz_oom

libfuzzer: $(FUZZERS)

# Each fuzzer for FUZZ_SECONDS, seeded from the examples and language tests.
# Every run has a step budget that ends it far within -timeout, so a slow
# input is an unmetered operation and a finding (docs/metering.md 5), as is
# any sanitizer report or crash. fuzz_oom runs without a memory limit, so
# out-of-memory inputs are not. Each input is checked for leaks; the fork
# parent's own check at exit is off, as libFuzzer's driver leaks there.
FUZZ_SECONDS ?= 60
FUZZ_CORPUS = $(OBJDIR)/fuzz/corpus
fuzz: $(FUZZERS)
	mkdir -p $(FUZZ_CORPUS)
	for f in examples/*.py tests/spec/*/*.py; do cp $$f $(FUZZ_CORPUS)/$$(echo $$f | tr / _); done
	for fuzzer in $(FUZZERS); do \
		ASAN_OPTIONS=leak_check_at_exit=0 ./$$fuzzer -dict=fuzz/fuzz.dict -fork=2 -ignore_ooms=1 -timeout=10 -rss_limit_mb=2048 \
			-max_total_time=$(FUZZ_SECONDS) -artifact_prefix=$(OBJDIR)/fuzz/ $(FUZZ_CORPUS) || exit 1; \
	done

fuzz/fuzz_eval fuzz/fuzz_compile: fuzz/%: $(OBJDIR)/fuzz/%.o $(FUZZ_OBJS)
	$(FUZZ_CC) $^ $(LIB_FUZZING_ENGINE) $(LDLIBS) -o $@

# fuzz_spyc runs spyc's main, renamed, over the fuzzer's engine.
fuzz/fuzz_spyc: fuzz/fuzz_spyc.c $(OBJDIR)/spyc-main.c spyc/_spyc.c $(OBJDIR)/fuzz/spy.o $(OBJDIR)/fuzz/spy-std.o
	$(FUZZ_CC) $(FUZZ_CFLAGS) -Dmain=spyc_main $(filter %.c %.o,$^) $(LIB_FUZZING_ENGINE) $(LDLIBS) -o $@

# tests/oom includes the engine, so its fuzzer does too.

fuzz/fuzz_oom: fuzz/fuzz_oom.c tests/oom.c spy.c spy.h spy-unicode.h spy-intrinsics.h
	$(FUZZ_CC) $(FUZZ_CFLAGS) $< $(LIB_FUZZING_ENGINE) $(LDLIBS) -o $@


# The corpus make fuzz built, run once more by fuzz/replay.c under
# REPLAY_SANITIZERS: by default MemorySanitizer, which libFuzzer is not built
# with, for reads of uninitialized memory on every input the fuzzers kept.
REPLAY_SANITIZERS ?= memory
REPLAY_DIR = $(OBJDIR)/replay-$(REPLAY_SANITIZERS)
REPLAY_CFLAGS = -O1 -g -std=c11 -I. -fsanitize=$(REPLAY_SANITIZERS) -fno-sanitize-recover=all -fno-omit-frame-pointer
REPLAYS = $(REPLAY_DIR)/fuzz_eval $(REPLAY_DIR)/fuzz_compile $(REPLAY_DIR)/fuzz_spyc $(REPLAY_DIR)/fuzz_oom
fuzz-replay: $(REPLAYS)
	test -d $(FUZZ_CORPUS) || { echo "no corpus in $(FUZZ_CORPUS); run make fuzz"; exit 1; }
	for replay in $(REPLAYS); do find $(FUZZ_CORPUS) -type f -exec $$replay {} + || exit 1; done

$(REPLAY_DIR)/fuzz_eval $(REPLAY_DIR)/fuzz_compile: $(REPLAY_DIR)/%: fuzz/%.c fuzz/replay.c fuzz/fuzz_common.c fuzz/fuzz_common.h spy.c spy.h spy-std.c spy-std.h spy-unicode.h spy-intrinsics.h spy-std-modules.h spy-module.h
	mkdir -p $(dir $@)
	$(FUZZ_CC) $(REPLAY_CFLAGS) fuzz/replay.c $< fuzz/fuzz_common.c spy.c spy-std.c $(LDLIBS) -o $@

$(REPLAY_DIR)/fuzz_spyc: fuzz/fuzz_spyc.c fuzz/replay.c $(OBJDIR)/spyc-main.c spyc/_spyc.c spy.c spy.h spy-std.c spy-std.h spy-unicode.h spy-intrinsics.h spy-std-modules.h spy-module.h
	mkdir -p $(dir $@)
	$(FUZZ_CC) $(REPLAY_CFLAGS) -Dmain=spyc_main -c $(OBJDIR)/spyc-main.c -o $@-main.o
	$(FUZZ_CC) $(REPLAY_CFLAGS) fuzz/replay.c $< $@-main.o spyc/_spyc.c spy.c spy-std.c $(LDLIBS) -o $@

$(REPLAY_DIR)/fuzz_oom: fuzz/fuzz_oom.c fuzz/replay.c tests/oom.c spy.c spy.h spy-unicode.h spy-intrinsics.h
	mkdir -p $(dir $@)
	$(FUZZ_CC) $(REPLAY_CFLAGS) fuzz/replay.c $< $(LDLIBS) -o $@

$(OBJDIR)/fuzz/spy.o $(OBJDIR)/fuzz/spy-std.o: $(OBJDIR)/fuzz/%.o: %.c spy.h spy-std.h spy-unicode.h spy-intrinsics.h spy-std-modules.h spy-module.h
	mkdir -p $(dir $@)
	$(FUZZ_CC) $(FUZZ_CFLAGS) -c $< -o $@

$(OBJDIR)/fuzz/fuzz_common.o $(OBJDIR)/fuzz/fuzz_eval.o $(OBJDIR)/fuzz/fuzz_compile.o: $(OBJDIR)/fuzz/%.o: fuzz/%.c fuzz/fuzz_common.h spy.h spy-std.h
	mkdir -p $(dir $@)
	$(FUZZ_CC) $(FUZZ_CFLAGS) -c $< -o $@

# Measures the engine and its packages and rewrites docs/benchmark.md.
# BASELINE=DIR also runs a checkout built with make bin/spy, alternated with
# this tree; the JavaScript package needs WASI_SDK, the NuGet packages dotnet.
bench: bin/spy bin/spyc libspy.a examples/fib.so
	python3 bench/report.py $(BASELINE)

# Every test, the packages' worker and generated programs included, under
# SANITIZERS: AddressSanitizer with leak checking and UndefinedBehaviorSanitizer
# by default, or SANITIZERS=memory with clang for reads of uninitialized
# memory. No report is recoverable, and every report lands in one file
# (tests/sanitize.c), which must hold nothing but the warnings for
# allocations too large for the runtime, which return NULL.
SANITIZE_CFLAGS = -O1 -g -std=c11 -Wall -Wextra -Wpedantic -Wimplicit-fallthrough -fsanitize=$(SANITIZERS) -fno-sanitize-recover=all -fno-omit-frame-pointer
SANITIZE_DIR = $(abspath $(OBJDIR))/sanitize
sanitize:
	$(MAKE) clean
	mkdir -p $(SANITIZE_DIR)
	$(CC) $(SANITIZE_CFLAGS) -DREPORT='"$(SANITIZE_DIR)/report"' -c tests/sanitize.c -o $(SANITIZE_DIR)/sanitize.o
	SPY_TEST_TIMEOUT=600 $(MAKE) CONFIG_PGO=n CFLAGS='$(SANITIZE_CFLAGS)' LDFLAGS='-fsanitize=$(SANITIZERS) $(SANITIZE_DIR)/sanitize.o' test test-binding; \
	status=$$?; if grep -qv 'Sanitizer failed to allocate 0x' $(SANITIZE_DIR)/report; then cat $(SANITIZE_DIR)/report; exit 1; fi; exit $$status

# The specification suite with an automatic collection at the first point one
# may happen (a statement boundary) after GC_STRESS new values that can form
# cycles: a value missing from the collector's trace then fails a test instead
# of waiting for an unlucky schedule. GC_STRESS=1 collects as often as possible.
GC_STRESS = 1024
GC_STRESS_DIR = $(OBJDIR)/gc-stress
test-gc-stress:
	mkdir -p $(GC_STRESS_DIR)
	$(CC) $(CFLAGS) -DSPY_GC_STRESS=$(GC_STRESS) tests/run-spec.c spy.c $(LDLIBS) -o $(GC_STRESS_DIR)/run-spec
	SPY_TEST_TIMEOUT=600 python3 tests/spec_runner.py $(GC_STRESS_DIR)/run-spec --strict

# The specification suite and the C API tests built so that a machine started
# while another runs, with no host function called between them, aborts: a
# Python call re-entering the evaluator from C cannot pause there.
NESTING_DIR = $(OBJDIR)/nesting
test-nesting: examples/fib.so $(if $(MANYAN),,$(TLA_JAR))
	mkdir -p $(NESTING_DIR)
	$(CC) $(CFLAGS) -DSPY_NESTING_CHECK tests/run-spec.c spy.c $(LDLIBS) -o $(NESTING_DIR)/run-spec
	$(CC) $(CFLAGS) -DSPY_NESTING_CHECK tests/api.c spy-std.c spy.c $(LDLIBS) -o $(NESTING_DIR)/api
	$(CC) $(CFLAGS) -DSPY_NESTING_CHECK cli.c spy-std.c spy.c $(LDLIBS) -o $(NESTING_DIR)/spy
	$(NESTING_DIR)/api examples/fib.so
	python3 tests/spec_runner.py $(NESTING_DIR)/run-spec --strict
	$(PYTHON) tests/std.py $(NESTING_DIR)/spy
	python3 tests/tla_check.py $(NESTING_DIR)/run-spec $(TLA_CHECKER)

# Line and branch coverage of make test and the package tests, with clang:
# code no test executes is code no sanitizer run has checked, so every line of
# the engine must run (tools/coverage.py lists the ones that do not). The profile
# path is compiled in, since the test runners clear the environment, and
# mapped at startup (%c), before the worker's sandbox forbids opening it.
# Threads and the processes sharing a profile file count atomically: a lost
# increment can make a count llvm-cov derives by subtraction zero. tests/oom
# runs in one process, since its workers would contend for those counters.
COVERAGE_DIR = $(abspath $(OBJDIR))/coverage
COVERAGE_PROFILE = -fprofile-instr-generate=$(COVERAGE_DIR)/%c%4m.profraw -fprofile-update=atomic
LLVM_COV ?= llvm-cov
coverage:
	$(MAKE) clean
	mkdir -p $(COVERAGE_DIR)
	SPY_OOM_JOBS=1 SPY_TEST_TIMEOUT=600 $(MAKE) CONFIG_PGO=n CC=clang CFLAGS='-O1 -g -std=c11 $(COVERAGE_PROFILE) -fcoverage-mapping -mllvm -runtime-counter-relocation' \
		LDFLAGS='$(COVERAGE_PROFILE)' test test-binding
	$(LLVM_PROFDATA) merge -o $(COVERAGE_DIR)/all.profdata $(COVERAGE_DIR)/*.profraw
	$(LLVM_COV) report -instr-profile=$(COVERAGE_DIR)/all.profdata ./bin/spy -object ./bin/spyc -object ./tests/run-spec \
		-object ./tests/api -object ./tests/oom -object ./spy-worker spy.c spyc/_spyc.c spy-std.c cli.c spy-worker.c
	$(LLVM_COV) show -format=html -output-dir=$(COVERAGE_DIR)/html -instr-profile=$(COVERAGE_DIR)/all.profdata ./bin/spy \
		-object ./bin/spyc -object ./tests/run-spec -object ./tests/api -object ./tests/oom -object ./spy-worker spy.c spyc/_spyc.c spy-std.c cli.c spy-worker.c
	@echo "Annotated sources: $(COVERAGE_DIR)/html/index.html"
	$(LLVM_COV) export -format=lcov -instr-profile=$(COVERAGE_DIR)/all.profdata ./bin/spy -object ./bin/spyc -object ./tests/run-spec \
		-object ./tests/api -object ./tests/oom -object ./spy-worker spy.c spyc/_spyc.c spy-std.c cli.c spy-worker.c > $(COVERAGE_DIR)/all.lcov
	python3 tools/coverage.py $(COVERAGE_DIR)/all.lcov spy.c spyc/_spyc.c spy-std.c cli.c spy-worker.c

clean:
	rm -f bin/spy bin/spyc spy-worker run-cython *.o *.a tests/*.o tests/api tests/oom tests/threads tests/metering tests/run-spec bench/*.o bench/compiler examples/fib.so $(FUZZERS)
	rm -rf $(OBJDIR) examples/fib.so.dSYM java/licenses java/*/native java/*/target dotnet/licenses dotnet/*/runtimes dotnet/*/bin dotnet/*/obj dotnet/tests/*/bin dotnet/tests/*/obj dotnet/packages bench/dotnet/bin bench/dotnet/obj
