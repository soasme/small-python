"""Generated executables run without the Python source or libpython."""

import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent


def build(*sources, binary):
    """The sources with the engine's libspy.a, under the build's flags (a sanitizer build's included)."""
    flags = shlex.split(os.environ.get("CFLAGS", "-O2 -std=c11 -Wall -Wextra -Wpedantic"))
    subprocess.run([*shlex.split(os.environ.get("CC", "cc")), *flags, "-I", str(ROOT), *map(str, sources), str(ROOT / "libspy.a"),
                    *shlex.split(os.environ.get("LDFLAGS", "")), "-lm", "-o", str(binary)], check=True)


BARE = "print('standalone', sum(range(10)), 'sys' in globals())\n"
STANDARD = "import sys\nprint('standalone', sum(range(10)), sys.modules['sys'] is sys)\n"
for program, extra, expected in [(BARE, [], "standalone 45 False\n"),
                                 (STANDARD, [str(ROOT / "libspy-std.a")], "standalone 45 True\n")]:
    with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
        directory = Path(temp)
        source = directory / "hello source.py"
        generated = directory / "hello generated.c"
        binary = directory / "hello program"
        source.write_text(program, encoding="utf-8")
        subprocess.run([str(ROOT / "bin" / "spyc"), "-e", "-o", str(generated), str(source)], check=True)
        build(generated, *extra, binary=binary)
        source.unlink()
        generated.unlink()
        result = subprocess.run([str(binary)], check=True, capture_output=True, text=True, cwd=directory)
        assert result.stdout == expected, result
print("Standalone C generation, compilation, and execution passed")

for program, library, expected in [(BARE, "libspy.a", "standalone 45 False\n"),
                                   (STANDARD, "libspy-std.a", "standalone 45 True\n")]:
    with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
        directory = Path(temp)
        source = directory / "hello source.py"
        source.write_text(program, encoding="utf-8")
        result = subprocess.run([str(ROOT / "bin" / "spyc"), "-v", str(source)],
                                cwd=directory, check=True, capture_output=True, text=True)
        assert f"-I {ROOT} " in result.stdout and f" {ROOT / library} " in result.stdout, result.stdout
        subprocess.run([str(ROOT / "bin" / "spyc"), "-e", str(source)], cwd=directory, check=True)
        assert (directory / "out.c").exists()
        source.unlink()
        result = subprocess.run(["./a.out"], check=True, capture_output=True, text=True, cwd=directory)
        assert result.stdout == expected, result

def contract(args, status, message, kept, removed, env={}, spyc=ROOT / "bin" / "spyc", signal_number=None, fake=True):
    with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
        directory = Path(temp)
        (directory / "tmp").mkdir()
        (directory / "one.py").write_text("print(1)\n", encoding="utf-8")
        for name in ("prog", "prog.c", "m.json", "p.d"):
            (directory / name).write_text("old", encoding="utf-8")
        command = [str(spyc), *args, "one.py"]
        environment = {**os.environ, "TMPDIR": str(directory / "tmp"), **env}
        if signal_number and not fake:
            process = subprocess.Popen(command, cwd=directory, env=environment, stderr=subprocess.PIPE, text=True)
            deadline = time.monotonic() + 30
            while subprocess.run(["pgrep", "-P", str(process.pid)], capture_output=True).returncode:
                if process.poll() is not None:
                    break
                assert time.monotonic() < deadline, "the compiler did not start"
            process.send_signal(signal_number)
            result = subprocess.CompletedProcess(command, process.wait(), "", process.stderr.read())
            if result.returncode == 0:
                return False
        elif signal_number:
            fake = directory / "bin"
            fake.mkdir()
            (fake / COMPILER).write_text('#!/bin/sh\nwhile [ "$1" != -o ]; do shift; done\n'
                                         '(trap "" INT TERM; sleep 1; echo new > "$2") &\n'
                                         'touch "$TMPDIR/../started"; sleep 0.2\n', encoding="utf-8")
            (fake / COMPILER).chmod(0o755)
            environment["PATH"] = f"{fake}{os.pathsep}{environment['PATH']}"
            process = subprocess.Popen(command, cwd=directory, env=environment, stderr=subprocess.PIPE, text=True)
            deadline = time.monotonic() + 30
            while not (directory / "started").exists():
                assert process.poll() is None and time.monotonic() < deadline, "the compiler did not start"
                time.sleep(0.001)
            process.send_signal(signal_number)
            result = subprocess.CompletedProcess(command, process.wait(), "", process.stderr.read())
            (directory / "started").unlink()
            time.sleep(2)
        else:
            result = subprocess.run(command, cwd=directory, env=environment, capture_output=True, text=True)
        assert result.returncode == status and message in result.stderr, (args, result)
        left = [path for path in (directory / "tmp").iterdir() if fake or path.name.startswith("spyc.")]
        assert not left, (args, left)
        for name in kept:
            assert (directory / name).read_text(encoding="utf-8") == "old", (args, name)
        for name in removed:
            assert not (directory / name).exists(), (args, name)
        files = [directory / name for name in ("prog", "prog.c", "m.json", "p.d")]
        if status == 0:
            assert all(path.read_bytes() != b"old" for path in files if path.name != "prog.c"), args
        else:
            assert all(not path.exists() or path.read_bytes() == b"old" for path in files), args
        return True


aux = ["--metafile", "m.json", "--deps", "p.d"]
with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
    (Path(temp) / "one.py").write_text("print(1)\n", encoding="utf-8")
    COMPILER = subprocess.run([str(ROOT / "bin" / "spyc"), "-v", "one.py"], cwd=temp, check=True,
                              capture_output=True, text=True).stdout.split()[0]
    assert "/" not in COMPILER, f"spyc runs {COMPILER} by path; build it with a compiler found on PATH"
with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
    alone = Path(temp) / "spyc"
    shutil.copy(ROOT / "bin" / "spyc", alone)
    shutil.copy(ROOT / "spy.h", Path(temp) / "spy.h")
    for args, status, message, kept, removed, env, spyc in [
        ([*aux, "-o", "prog"], 0, "", [], [], {}, ROOT / "bin" / "spyc"),
        ([*aux, "-o", "prog"], 1, "cannot write", ["prog", "m.json", "p.d"], [], {"TMPDIR": "/nonexistent"}, ROOT / "bin" / "spyc"),
        ([*aux, "-o", "prog"], 1, "cannot run", ["prog", "m.json", "p.d"], [], {"PATH": "/nonexistent"}, ROOT / "bin" / "spyc"),
        ([*aux, "-o", "prog"], 1, "libspy.a", ["m.json", "p.d"], ["prog"], {}, alone),
        (["-e", *aux, "-o", "missing/prog.c"], 1, "cannot write missing/prog.c", ["m.json", "p.d"], [], {}, ROOT / "bin" / "spyc"),
        (["--metafile", "missing/m.json", "--deps", "p.d", "-o", "prog"], 1, "cannot write missing/m.json", ["p.d"], ["prog"], {}, ROOT / "bin" / "spyc"),
        (["-e", "--metafile", "missing/m.json", "--deps", "p.d", "-o", "prog.c"], 1, "cannot write missing/m.json", ["p.d"], ["prog.c"], {}, ROOT / "bin" / "spyc"),
        (["--metafile", "m.json", "--deps", "missing/p.d", "-o", "prog"], 1, "cannot write missing/p.d", [], ["prog", "m.json"], {}, ROOT / "bin" / "spyc"),
        (["-e", "-c", "-o", "prog"], 2, "usage:", ["prog"], [], {}, ROOT / "bin" / "spyc"),
    ]:
        contract(args, status, message, kept, removed, env, spyc)
for signal_number in (signal.SIGINT, signal.SIGTERM):
    contract([*aux, "-o", "prog"], -signal_number, "", ["m.json", "p.d"], ["prog"], signal_number=signal_number)
    assert any(contract([*aux, "-o", "prog"], -signal_number, "", [], [], signal_number=signal_number, fake=False)
               for _ in range(10)), "the compiler ended before every signal"
print("Executable output passed")

ANSWER = """#include "spy-module.h"
SPY_MODULE int spy_init_answer(SPYContext *c, SPYValue *module) {
    SPYValue *value = spy_int(c, ANSWER);
    int status = value ? spy_set_attr(c, module, "value", value) : -1;
    spy_release(value);
    return status;
}
"""
with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
    directory = Path(temp)
    (directory / "app.py").write_text("import answer, fib\nprint(answer.value, fib.fib(10))\n", encoding="utf-8")
    (directory / "answer.py").write_text("value = 'source'\n", encoding="utf-8")
    (directory / "c modules").mkdir()
    (directory / "c modules/answer.c").write_text(ANSWER, encoding="utf-8")
    shutil.copy(ROOT / "examples/fib.c", directory / "c modules/fib.c")
    modules = ["c modules/answer.c", "c modules/fib.c"]
    result = subprocess.run([str(ROOT / "bin" / "spyc"), "-v", "--deps", "p.d", "-o", "prog", "app.py", *modules, "--", "-DANSWER=42"],
                            cwd=directory, check=True, capture_output=True, text=True)
    assert " c modules/answer.c c modules/fib.c -DANSWER=42 " in result.stdout, result.stdout
    assert (directory / "p.d").read_text(encoding="utf-8") == "prog: app.py c\\ modules/answer.c c\\ modules/fib.c\n"
    for name in ("app.py", "answer.py"):
        (directory / name).unlink()
    result = subprocess.run(["./prog"], cwd=directory, check=True, capture_output=True, text=True)
    assert result.stdout == "42 55\n", result
    (directory / "app.py").write_text("import fib\nprint(fib.fib(20))\n", encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-e", "-o", "prog.c", "app.py", "c modules/fib.c"], cwd=directory, check=True)
    build(directory / "prog.c", directory / "c modules/fib.c", binary=directory / "prog")
    result = subprocess.run(["./prog"], cwd=directory, check=True, capture_output=True, text=True)
    assert result.stdout == "6765\n", result
    (directory / "broken.c").write_text("this is not C\n", encoding="utf-8")
    (directory / "prog").unlink()
    result = subprocess.run([str(ROOT / "bin" / "spyc"), "-o", "prog", "app.py", "c modules/fib.c", "broken.c"], cwd=directory, capture_output=True, text=True)
    assert result.returncode == 1 and "broken.c" in result.stderr and not (directory / "prog").exists(), result
    (directory / "prog").write_text("old", encoding="utf-8")
    for args in (["app.py", "fib-2.c"], ["app.py", ".c"], ["-c", "app.py", "c modules/fib.c"], ["-e", "app.py", "--", "-lm"],
                 ["-c", "app.py", "--"], ["-o", "c modules/fib.c", "app.py", "c modules/fib.c"]):
        result = subprocess.run([str(ROOT / "bin" / "spyc"), *args], cwd=directory, capture_output=True, text=True)
        assert result.returncode == 2 and result.stderr.startswith("usage:"), (args, result)
    assert (directory / "prog").read_text(encoding="utf-8") == "old"
    assert (directory / "c modules/fib.c").read_text(encoding="utf-8") == (ROOT / "examples/fib.c").read_text(encoding="utf-8")
print("C modules passed")

def archive(directory, name, source, *flags):
    """libNAME.a holding source compiled under the build's flags."""
    flags = [*shlex.split(os.environ.get("CFLAGS", "-O2 -std=c11")), *flags]
    subprocess.run([*shlex.split(os.environ.get("CC", "cc")), *flags, "-I", str(ROOT), "-c", "-o", f"{name}.o", source],
                   cwd=directory, check=True)
    subprocess.run(["ar", "rcs", f"lib{name}.a", f"{name}.o"], cwd=directory, check=True)
    return directory / f"lib{name}.a"


with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
    directory = Path(temp)
    (directory / "c modules").mkdir()
    (directory / "c modules/answer.c").write_text(ANSWER, encoding="utf-8")
    shutil.copy(ROOT / "examples/fib.c", directory / "c modules/fib.c")
    archive(directory / "c modules", "answer", "answer.c", "-DANSWER=42")
    archive(directory / "c modules", "fib", "fib.c")
    (directory / "app.py").write_text("import answer, fib\nprint(answer.value, fib.fib(10))\n", encoding="utf-8")
    (directory / "answer.py").write_text("value = 'source'\n", encoding="utf-8")
    modules = ["c modules/libanswer.a", "c modules/fib.c"]
    result = subprocess.run([str(ROOT / "bin" / "spyc"), "-v", "--deps", "p.d", "-o", "prog", "app.py", *modules, "--", "-lm"],
                            cwd=directory, check=True, capture_output=True, text=True)
    assert " -x none c modules/libanswer.a c modules/fib.c -lm " + str(ROOT / "libspy.a") in result.stdout, result.stdout
    assert (directory / "p.d").read_text(encoding="utf-8") == "prog: app.py c\\ modules/libanswer.a c\\ modules/fib.c\n"
    (directory / "answer.py").unlink()
    result = subprocess.run(["./prog"], cwd=directory, check=True, capture_output=True, text=True)
    assert result.stdout == "42 55\n", result
    (directory / "app.py").write_text("import fib\nprint(fib.fib(20))\n", encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-e", "-o", "prog.c", "app.py", "c modules/libfib.a"], cwd=directory, check=True)
    build(directory / "prog.c", directory / "c modules/libfib.a", binary=directory / "prog")
    result = subprocess.run(["./prog"], cwd=directory, check=True, capture_output=True, text=True)
    assert result.stdout == "6765\n", result
    (directory / "other.c").write_text("int spy_init_other_name(void) { return 0; }\n", encoding="utf-8")
    archive(directory, "other", "other.c")
    (directory / "prog").unlink()
    result = subprocess.run([str(ROOT / "bin" / "spyc"), "-o", "prog", "app.py", "c modules/libfib.a", "libother.a"],
                            cwd=directory, capture_output=True, text=True)
    assert result.returncode == 1 and "spy_init_other" in result.stderr and not (directory / "prog").exists(), result
    (directory / "prog").write_text("old", encoding="utf-8")
    for args in (["app.py", "fib.a"], ["app.py", "c modules/fib.a"], ["app.py", "lib.a"], ["app.py", "li.a"],
                 ["app.py", ".a"], ["app.py", "libfib-2.a"], ["app.py", "c modules/fib.c", "c modules/libfib.a"],
                 ["app.py", "c modules/libfib.a", "c modules/libfib.a"], ["app.py", "c modules/fib.c", "c modules/fib.c"],
                 ["-c", "app.py", "c modules/libfib.a"], ["-o", "c modules/libfib.a", "app.py", "c modules/libfib.a"]):
        result = subprocess.run([str(ROOT / "bin" / "spyc"), *args], cwd=directory, capture_output=True, text=True)
        assert result.returncode == 2 and result.stderr.startswith("usage:"), (args, result)
    assert (directory / "prog").read_text(encoding="utf-8") == "old"
print("Archive modules passed")

with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
    directory = Path(temp)
    for name in ("pkg", "lib", "early", "late"):
        (directory / name).mkdir()
    (directory / "pkg/__init__.py").write_text("", encoding="utf-8")
    (directory / "pkg/answer.c").write_text(ANSWER, encoding="utf-8")
    (directory / "pkg/inner.c").write_text(ANSWER.replace("spy_init_answer", "spy_init_inner"), encoding="utf-8")
    shutil.copy(ROOT / "examples/fib.c", directory / "fib.c")
    (directory / "fib.py").write_text("raise SystemExit('fib.py must not shadow fib.c')\n", encoding="utf-8")
    (directory / "lib/answer.c").write_text(ANSWER, encoding="utf-8")
    archive(directory / "lib", "answer", "answer.c", "-DANSWER=0")
    (directory / "lib/libtwice.a").write_bytes((directory / "lib/libanswer.a").read_bytes())
    (directory / "early/order.py").write_text("value = 'early source'\n", encoding="utf-8")
    (directory / "late/order.c").write_text(ANSWER.replace("spy_init_answer", "spy_init_order"), encoding="utf-8")
    (directory / "app.py").write_text("import answer, fib, order, pkg.inner\nprint(answer.value, fib.fib(10), order.value, pkg.inner.value)\n",
                                      encoding="utf-8")
    result = subprocess.run([str(ROOT / "bin" / "spyc"), "-v", "-I", "lib", "-I", "early", "-I", "late", "--deps", "p.d", "-o", "prog",
                             "app.py", "--", "-DANSWER=42"], cwd=directory, check=True, capture_output=True, text=True)
    assert " -x none lib/answer.c fib.c pkg/inner.c -DANSWER=42 " in result.stdout, result.stdout
    assert (directory / "p.d").read_text(encoding="utf-8") == "prog: app.py early/order.py pkg/__init__.py lib/answer.c fib.c pkg/inner.c\n"
    result = subprocess.run(["./prog"], cwd=directory, check=True, capture_output=True, text=True)
    assert result.stdout == "42 55 early source 42\n", result
    (directory / "lib/answer.c").unlink()
    (directory / "app.py").write_text("import answer, fib\nprint(answer.value, fib.fib(10))\n", encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-I", "lib", "-o", "prog", "app.py"], cwd=directory, check=True)
    assert subprocess.run(["./prog"], cwd=directory, check=True, capture_output=True, text=True).stdout == "0 55\n"
    (directory / "named").mkdir()
    (directory / "named/answer.c").write_text(ANSWER, encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-I", "lib", "-o", "prog", "app.py", "named/answer.c", "--", "-DANSWER=7"],
                   cwd=directory, check=True)
    assert subprocess.run(["./prog"], cwd=directory, check=True, capture_output=True, text=True).stdout == "7 55\n"
    (directory / "app.py").write_text("import answer, pkg.answer\n", encoding="utf-8")
    result = subprocess.run([str(ROOT / "bin" / "spyc"), "-I", "lib", "-e", "-o", "x.c", "app.py"], cwd=directory, capture_output=True, text=True)
    assert result.returncode == 1 and result.stderr == "spyc: error: lib/libanswer.a and pkg/answer.c both define spy_init_answer\n", result
    assert not (directory / "x.c").exists()
    (directory / "app.py").write_text("import twice.part\n", encoding="utf-8")
    result = subprocess.run([str(ROOT / "bin" / "spyc"), "-I", "lib", "-e", "-o", "x.c", "app.py"], cwd=directory, capture_output=True, text=True)
    assert result.stderr == "app.py:1: error: No module named 'twice.part'; 'twice' is not a package\n", result
    (directory / "app.py").write_text("import pkg.inner, sys\n", encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-c", "--metafile", "m.json", "-o", "x.c", "app.py"], cwd=directory, check=True)
    assert "spy_init" not in (directory / "x.c").read_text(encoding="utf-8")
    imports = json.loads((directory / "m.json").read_text(encoding="utf-8"))["inputs"]["app.py"]["imports"]
    assert [(i["original"], i.get("external")) for i in imports] == [("pkg.inner", True), ("sys", True)], imports
print("Found C modules passed")

with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
    directory = Path(temp)
    (directory / "app.py").write_text("import sys\nprint('ran')\nsys.exit(eval(sys.argv[1]))\n", encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-o", "prog", "app.py"], cwd=directory, check=True)
    for code, status, stderr in (("None", 0, ""), ("3", 3, ""), ("256 + 7", 7, ""), ("-1", 255, ""), ("True", 1, ""),
                                 ("False", 0, ""), ("2 ** 70", 255, ""), ("type('I', (int,), {})(4)", 4, ""),
                                 ("'bye'", 1, "bye\n"), ("1.5", 1, "1.5\n"), ("1 / 0", 1, "<string>:1: ZeroDivisionError: division by zero\n")):
        result = subprocess.run(["./prog", code], cwd=directory, capture_output=True, text=True)
        errors = "".join(line for line in result.stderr.splitlines(True) if not line.startswith("LLVM Profile"))
        assert (result.returncode, result.stdout, errors) == (status, "ran\n", stderr), (code, result)
    (directory / "app.py").write_text("class C:\n    def __str__(self): raise ValueError\nraise SystemExit(C())\n", encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-o", "prog", "app.py"], cwd=directory, check=True)
    result = subprocess.run(["./prog"], cwd=directory, capture_output=True, text=True)
    assert result.returncode == 1 and "Error" not in result.stderr, result
print("Built program exit statuses passed")

with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
    directory = Path(temp)
    (directory / "app.py").write_text("import sys\nprint(sys.argv == sys.orig_argv, sys.argv is not sys.orig_argv, sys.argv)\n"
                                      "with open(sys.argv[1]) as f:\n    print(f.read())\n", encoding="utf-8")
    (directory / "data file").write_text("contents", encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-o", "prog", "app.py"], cwd=directory, check=True)
    result = subprocess.run([b"./prog", b"data file", "é".encode(), b"\xff", b""], cwd=directory, capture_output=True)
    assert result.stdout == "True True ['./prog', 'data file', 'é', '\\udcff', '']\ncontents\n".encode(), result
    result = subprocess.run(["./prog", "../data file"], cwd=directory, capture_output=True, text=True)
    assert result.returncode == 1 and "Error" in result.stderr, result
    (directory / "gone").mkdir()
    (directory / "app.py").write_text("import sys\nprint(sys.argv[1:])\nopen('x')\n", encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-o", "prog", "app.py"], cwd=directory, check=True)
    result = subprocess.run("cd gone && rmdir ../gone && ../prog arg", shell=True, cwd=directory, capture_output=True, text=True)
    assert result.returncode == 1 and result.stdout == "['arg']\n" and "Error: " in result.stderr, result
print("Command line and working directory passed")

HOST = """#include "spy.h"
#include <stdio.h>
extern const char spy_hello_source[];
static SPYValue *answer(SPYContext *c, size_t argc, SPYValue *const *argv, void *data) {
    (void)argc; (void)argv; (void)data;
    return spy_int(c, 42);
}
static int output(SPYContext *c, void *p, const char *s, size_t n) { (void)c; return fwrite(s, 1, n, p) == n ? 0 : -1; }
int main(void) {
    SPYContext *c = spy_context_new();
    if (!c) return 1;
    spy_set_output(c, output, NULL, stdout);
    int status = spy_define(c, "answer", answer, NULL) || spy_exec(c, spy_hello_source, "hello.py");
    spy_context_free(c);
    return status;
}
"""
with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
    directory = Path(temp)
    source, generated, host, binary = (directory / name for name in ("hello source.py", "hello generated.c", "host.c", "host program"))
    source.write_text("print('hosted', answer())\n", encoding="utf-8")
    host.write_text(HOST, encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-c", "-o", str(generated), str(source)], check=True)
    assert "int main" not in generated.read_text(encoding="utf-8")
    build(host, generated, binary=binary)
    source.unlink()
    result = subprocess.run([str(binary)], check=True, capture_output=True, text=True, cwd=directory)
    assert result.stdout == "hosted 42\n", result
    source.write_text("import sys\n", encoding="utf-8")
    subprocess.run([str(ROOT / "bin" / "spyc"), "-c", "-o", str(generated), str(source)], check=True)
    assert "spy_std" not in generated.read_text(encoding="utf-8")
print("Source-only generation for a host program passed")

repl = subprocess.run(
    [str(ROOT / "bin" / "spy"), "-i"],
    input="x = 40\nx + 2\ndef double(n):\n    return n * 2\n\ndouble(x)\n",
    capture_output=True, text=True, check=True, timeout=10,
)
assert not repl.stderr, repl.stderr
assert ">>> 42\n" in repl.stdout and ">>> 80\n" in repl.stdout, repl.stdout
print("Interactive globals and multiline function definition passed")

for args, stdin, status, stdout, stderr in [
    (["-c", "raise SystemExit(3)"], "", 3, "", ""),
    (["-c", "raise SystemExit('bye')"], "", 1, "", "bye\n"),
    (["-c", "raise SystemExit()"], "", 0, "", ""),
    (["-c", "raise SystemExit(True)"], "", 1, "", ""),
    (["-c", "raise SystemExit(type('I', (int,), {})(260))"], "", 4, "", ""),
    (["-c", "raise SystemExit(2 ** 70)"], "", 255, "", ""),
    (["-c", "1/0"], "", 1, "", 'Traceback (most recent call last):\n  File "<string>", line 1, in <module>\n'
                               "ZeroDivisionError: division by zero\n"),
    (["-c", "print(input('> '), flush=True)"], "abc\n", 0, "> abc\n", ""),
    (["-O", "-c", "assert False; print(__debug__)"], "", 0, "False\n", ""),
    (["-OO", "-c", "def f():\n 'doc'\nprint(f.__doc__)"], "", 0, "None\n", ""),
    (["--bogus"], "", 2, "", "usage:"),
    (["-c"], "", 2, "", "usage:"),
    (["-i", "x"], "", 2, "", "usage:"),
    (["--version", "x"], "", 2, "", "usage:"),
    (["-c", "import sys; print(sys.argv)", "a", "-b", "", "-c"], "", 0, "['-c', 'a', '-b', '', '-c']\n", ""),
    (["-", "q", "--version"], "import sys; print(sys.argv)", 0, "['-', 'q', '--version']\n", ""),
    ([], "import sys; print(sys.argv)", 0, "['']\n", ""),
    (["--mount", ".", "-OO", "-c", "import sys; print(sys.orig_argv[1:])", "a"], "", 0,
     "['--mount', '.', '-OO', '-c', 'import sys; print(sys.orig_argv[1:])', 'a']\n", ""),
    (["-", "q"], "import sys; print(sys.orig_argv[1:])", 0, "['-', 'q']\n", ""),
]:
    result = subprocess.run([str(ROOT / "bin" / "spy"), *args], input=stdin, capture_output=True, text=True, timeout=60)
    assert (result.returncode, result.stdout) == (status, stdout) and result.stderr.startswith(stderr), (args, result)
with tempfile.TemporaryDirectory(prefix="spy argv ") as temp:
    script = Path(temp) / "args.py"
    script.write_text("import sys; print(sys.argv, sys.orig_argv[1:])\n", encoding="utf-8")
    result = subprocess.run([str(ROOT / "bin" / "spy"), "-O", str(script), "-i", b"caf\xc3\xa9", b"\xff"],
                            capture_output=True, text=True, check=True)
    assert result.stdout == f"[{str(script)!r}, '-i', 'café', '\\udcff'] ['-O', {str(script)!r}, '-i', 'café', '\\udcff']\n", result
    shell = subprocess.run([str(ROOT / "bin" / "spy"), "-i"], input="import sys\nsys.orig_argv[1:]\n", capture_output=True, text=True, check=True)
    assert ">>> ['-i']\n" in shell.stdout, shell
    shell = subprocess.run([str(ROOT / "bin" / "spy"), "-i"], input="import sys\nsys.argv\n", capture_output=True, text=True, check=True)
    assert ">>> ['']\n" in shell.stdout, shell
print("spy exit statuses, error reports, input, arguments, and usage passed")

with tempfile.TemporaryDirectory(prefix="spy executable ") as temp:
    source, helper = Path(temp) / "main.py", Path(temp) / "helper.py"
    source.write_text("import helper\n", encoding="utf-8")
    helper.write_text("x = 1\n" * 3, encoding="utf-8")
    result = subprocess.run([str(ROOT / "bin" / "spyc"), "-e", "--analyze", "-o", str(Path(temp) / "main.c"), str(source)],
                            capture_output=True, text=True, check=True)
    assert [line.rsplit(None, 1) for line in result.stderr.splitlines()[1:]] == [
        [" " * 4 + str(helper), "18"], [" " * 4 + str(source), "14"]], result.stderr
print("spyc --analyze passed")
