"""Compare instruction counts of this tree and a baseline under callgrind.

Usage: python3 bench/instructions.py BASELINE [--limit PERCENT]

BASELINE is the directory of another checkout. Both trees build `bin/spy`
with make and `$CC`, profile-guided as a release is, and link
`bench/compiler.c` with that build's `spy.o`; they then run under
`valgrind --tool=callgrind`: every program in bench/programs, and each
compiler workload's compile and execute phase at 50 and 150 operations,
whose difference is the cost of 100 operations without start-up. Counts do
not depend on load, so one run is enough. The table goes to standard output
and, in GitHub Actions, to the job summary. The exit status is 1 when a
count grows by more than PERCENT (default 1).
"""

import argparse
import concurrent.futures
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

import compare
import compiler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(tree, directory, name):
    cc = os.environ.get("CC", "cc")
    subprocess.run(["make", "-s", "-C", tree, f"CC={cc}", "bin/spy", ".obj/spy.o"], check=True, stdout=subprocess.DEVNULL)
    spy = os.path.join(directory, name + "-spy")
    bench = os.path.join(directory, name + "-compiler")
    shutil.copy(os.path.join(tree, "bin", "spy"), spy)
    subprocess.run(shlex.split(cc) + ["-O2", "-std=c11", "-I", tree, "-o", bench, os.path.join(tree, "bench", "compiler.c"),
                                      os.path.join(tree, ".obj", "spy.o"), "-lm"], check=True)
    return spy, bench


def instructions(command):
    result = subprocess.run(["valgrind", "--tool=callgrind", "--callgrind-out-file=/dev/null", *command],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        sys.exit(f"instructions: {' '.join(command)} exited {result.returncode}\n{result.stderr}")
    return int(re.search(r"refs:\s*([0-9,]+)", result.stderr).group(1).replace(",", ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("baseline")
    parser.add_argument("--limit", type=float, default=1.0)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="spy-instructions-") as directory:
        builds = {"baseline": build(os.path.abspath(args.baseline), directory, "baseline"),
                  "spy": build(ROOT, directory, "spy")}
        runs = {}
        for program in sorted(f[:-3] for f in os.listdir(compare.PROGRAMS) if f.endswith(".py")):
            for name, (spy, _) in builds.items():
                runs[program, name, 0] = [spy, os.path.join(compare.PROGRAMS, program + ".py")]
        for workload, source in compiler.workloads():
            path = os.path.join(directory, workload + ".py")
            with open(path, "w") as f:
                f.write(source)
            for phase in ("compile", "execute"):
                for name, (_, bench) in builds.items():
                    for n in (50, 150):
                        runs[f"{workload} {phase}", name, n] = [bench, phase, path, str(n)]
        with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
            counts = dict(zip(runs, pool.map(instructions, runs.values())))
    rows, worse = [], []
    for measure in dict.fromkeys(key[0] for key in runs):
        old, new = ((counts[measure, name, 150] - counts[measure, name, 50]
                     if (measure, name, 150) in counts else counts[measure, name, 0]) for name in builds)
        change = (new / old - 1) * 100
        rows.append(f"| {measure} | {old:,} | {new:,} | {change:+.2f}% |")
        if change > args.limit:
            worse.append(measure)
    out = "\n".join([
        f"Instructions under callgrind, `make CC={os.environ.get('CC', 'cc')}`; compiler workloads count "
        f"100 operations (150 minus 50). Limit +{args.limit:g}%.", "",
        "| Measure | Baseline | spy | Change |", "| --- | ---: | ---: | ---: |", *rows, "",
        f"Over the limit: {', '.join(worse)}." if worse else "Nothing over the limit.", ""])
    print(out)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(out)
    sys.exit(1 if worse else 0)


if __name__ == "__main__":
    main()
