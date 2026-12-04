"""Measure the engine and write docs/benchmark.md.

Usage: python3 bench/report.py [BASELINE]

Runs every benchmark in bench/ on the tree's build and writes the report.
BASELINE is the directory of another checkout built with `make bin/spy`;
the programs, the lifecycle and the compiler then run on it too, alternated
with this tree. Engines other than spy run when found: the pinned CPython
3.15 oracle is required and is the reference, CPython 3.14, PyPy and
MicroPython are optional.
"""

import datetime
import os
import platform
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile

import compare
import compiler
import native
import spyc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(ROOT, "docs", "benchmark.md")
ROUNDS = 3
OPTIONAL = [("CPython 3.14", "python3.14"), ("PyPy", "pypy3"), ("MicroPython", "micropython -X heapsize=512M")]


def output(*command, cwd=ROOT):
    return subprocess.run(command, capture_output=True, text=True, check=True, cwd=cwd).stdout.strip()


def make_variable(name):
    return subprocess.run(["make", "-s", "--no-print-directory", "-f", "Makefile", "-f", "-", "print"],
                          input=f"print:\n\t@echo $({name})\n", capture_output=True, text=True, check=True,
                          cwd=ROOT).stdout.strip()


def processor():
    if sys.platform == "darwin":
        return output("sysctl", "-n", "machdep.cpu.brand_string")
    with open("/proc/cpuinfo") as f:
        return next(line.split(":", 1)[1].strip() for line in f if line.startswith("model name"))


def memory():
    if sys.platform == "darwin":
        return int(output("sysctl", "-n", "hw.memsize"))
    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")


def version(command):
    words = shlex.split(command)
    result = subprocess.run(words[:1] + ["--version"], capture_output=True, text=True)
    return (result.stdout or result.stderr).strip().splitlines()[0].split(";")[0]


def release():
    with open(os.path.join(ROOT, "Changelog")) as f:
        return re.search(r"[0-9]+\.[0-9]+\.[0-9]+", f.readline()).group(0)


def engines(baseline):
    oracle = next((p for p in ("tests/upstream/cpython-build/python.exe", "tests/upstream/cpython-build/python")
                   if os.path.exists(os.path.join(ROOT, p))), None)
    if not oracle:
        sys.exit("report: the pinned CPython oracle is missing; run make oracle")
    found = [("CPython 3.15", os.path.join(ROOT, oracle)), ("spy", os.path.join(ROOT, "bin", "spy"))]
    if baseline:
        found.append((f"spy {version(os.path.join(baseline, 'bin', 'spy')).split()[-1]} (baseline)",
                      os.path.join(baseline, "bin", "spy")))
    return found + [(name, command) for name, command in OPTIONAL if shutil.which(shlex.split(command)[0])]


def programs(found):
    rounds = [compare.compare(found if i % 2 == 0 else found[:1] + found[1:][::-1]) for i in range(ROUNDS)]
    order = [name for name, _ in found]
    merged = {}
    for program in rounds[0]:
        cells = []
        for column, (name, _) in enumerate(found):
            results = []
            for i, measured in enumerate(rounds):
                at = column if i % 2 == 0 or column == 0 else len(found) - column
                results.append(measured[program][at])
            failed = next((r for r in results if isinstance(r, str)), None)
            cells.append(failed or (statistics.median(r[0] for r in results), max(r[1] for r in results)))
        merged[program] = cells
    return order, merged


def lifecycle(builds):
    results = {name: [] for name, _ in builds}
    for i in range(ROUNDS):
        for name, executable in builds if i % 2 == 0 else builds[::-1]:
            text = output(executable)
            results[name].append(float(re.search(r"([0-9.]+) us", text).group(1)))
    return {name: statistics.median(values) for name, values in results.items()}


def build(source_tree, bench, directory):
    executable = os.path.join(directory, bench + str(len(os.listdir(directory))))
    subprocess.run([make_variable("CC"), *shlex.split(make_variable("CFLAGS")), "-o", executable,
                    os.path.join(source_tree, "bench", bench + ".c"), os.path.join(source_tree, "spy.c"), "-lm"],
                   check=True)
    return executable


def shown(command, baseline):
    if baseline and command.startswith(baseline + os.sep):
        return "$(BASELINE)" + command[len(baseline):]
    return os.path.relpath(command, ROOT) if os.path.isabs(command) else command


def describe(program):
    with open(os.path.join(compare.PROGRAMS, program + ".py")) as f:
        return f.readline().lstrip("# ").strip()


def time_cell(result):
    if isinstance(result, str):
        return result
    median = result[0]
    return f"{median * 1000:.1f} ms" if median < 1 else f"{median:.2f} s"


def memory_cell(result):
    return result if isinstance(result, str) else f"{result[1] / 2**20:.1f}"


def table(header, rows, left=1):
    lines = ["| " + " | ".join(header) + " |",
             "|" + " --- |" * left + " ---: |" * (len(header) - left)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def main():
    baseline = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else None
    found = engines(baseline)
    trees = [("spy", ROOT)] + ([(found[2][0], baseline)] if baseline else [])
    commit = output("git", "rev-parse", "--short", "HEAD")
    dirty = " (with uncommitted changes)" if output("git", "status", "--porcelain", "--untracked-files=no") else ""
    names, results = programs(found)
    with tempfile.TemporaryDirectory() as directory:
        lifecycles = lifecycle([(name, build(tree, "lifecycle", directory)) for name, tree in trees])
        compiled = compiler.compare([(name, build(tree, "compiler", directory)) for name, tree in trees], 7, 200)
    spyc_rows = spyc.measure()
    native_rows = native.measure()
    out = [
        "# Benchmarks",
        "",
        f"Generated by `make bench` (`bench/report.py`) on {datetime.date.today().isoformat()}"
        f" at `{commit}`{dirty}, for {release()}. Do not edit by hand.",
        "",
        "## Platform",
        "",
        table(["Item", "Value"], [
            ("Processor", processor()),
            ("Memory", f"{memory() / 2**30:.0f} GiB"),
            ("System", f"{platform.system()} {platform.release()} {platform.machine()}"),
            ("C compiler", version(make_variable("CC"))),
            ("CFLAGS", f"`{make_variable('CFLAGS')}`"),
        ], left=2),
        "",
        "## Engines",
        "",
        table(["Engine", "Version", "Executable"], [
            (name, version(command), f"{os.path.getsize(shutil.which(shlex.split(command)[0])):,} bytes")
            for name, command in found], left=2),
        "",
        "## Programs",
        "",
        "Each program runs as a fresh process, `startup` 30 times and the others 5 times, in each of "
        f"{ROUNDS} rounds of `bench/compare.py`; engine order alternates between rounds. A cell is the "
        "median over the rounds of each round's median wall time. A run counts only when its output "
        f"matches {found[0][0]}'s; otherwise the cell says *wrong*, or *error* for a non-zero exit.",
        "",
        table(["Program", "Exercises"], [(p, describe(p)) for p in results], left=2),
        "",
        "### Wall time",
        "",
        table(["Program"] + names, [[p] + [time_cell(r) for r in cells] for p, cells in results.items()]),
        "",
        "### Peak memory (MiB)",
        "",
        "Largest peak resident set size over every run.",
        "",
        table(["Program"] + names, [[p] + [memory_cell(r) for r in cells] for p, cells in results.items()]),
        "",
        "## Embedding lifecycle",
        "",
        "`bench/lifecycle.c`: create a context, run `print('Hello, world!')` with output discarded, "
        f"free the context; CPU time per lifecycle over 20,000, median of {ROUNDS} alternated runs.",
        "",
        table(["Build", "CPU time"], [(name, f"{us:.1f} µs") for name, us in lifecycles.items()]),
        "",
        "## Size",
        "",
        table(["Build", "Executable"], [(name, f"{os.path.getsize(os.path.join(tree, 'bin', 'spy')):,} bytes")
                                        for name, tree in trees]),
        "",
        "## Compiling and executing",
        "",
        "`bench/compiler.c` through `bench/compiler.py`: CPU µs per `compile` (and release) or per `exec` "
        "of the compiled code, median of 7 alternated rounds of 200 operations.",
        "",
        table(["Workload", "Phase"] + [name for name, _ in trees],
              [key.split("/") + [f"{statistics.median(s[name]) * 1e6:.2f}" for name, _ in trees]
               for key, s in compiled.items()], left=2),
        "",
        "## spyc",
        "",
        "`bench/spyc.py` on `bench/programs/startup.py`: builds are medians of 7, start-ups the median "
        "of 10 alternated rounds of 30 runs.",
        "",
        table(["Measure", "Result"], spyc_rows),
        "",
        "## Native modules",
        "",
        "`bench/native.py`: building `examples/fib.c`, then imports in fresh processes, the median of 10 "
        "alternated rounds of 30 runs.",
        "",
        table(["Measure", "Result"], native_rows),
        "",
    ]
    with open(REPORT, "w") as f:
        f.write("\n".join(out))
    print(f"wrote {os.path.relpath(REPORT, ROOT)}")


if __name__ == "__main__":
    main()
