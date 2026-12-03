#!/usr/bin/env python3
"""Check the public C API in spy.h and generate the native-module header.

    tools/api.py                  write spy-module.h from spy.h
    tools/api.py --check LIB      check that docs/api.md declares exactly what
                                  spy.h declares, LIB exports exactly the
                                  declared functions, and spy.h stays
                                  compatible with the last release

Compatibility compiles the release's declarations against the current
header, so the compiler, not this script, judges each signature.
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "docs/api.md"
MODULE = ROOT / "spy-module.h"
TOKEN = re.compile(r"/\*.*?\*/|#[^\n]*|[^;/#]*(?:/(?!\*)[^;/#]*)*;", re.S)


def comment_text(comment):
    lines = [re.sub(r"^\s*\*? ?", "", line) for line in comment[2:-2].splitlines()]
    return " ".join(line.strip() for line in lines if line.strip())


def parse(header):
    """Sections of (title, [(text, [declaration])]). A comment documents the
    declarations that follow it up to a blank line; a section's own comment
    is the text of its first block. Declarations before the first section
    fall in an untitled one."""
    sections, block, previous = [("", [])], None, 0
    for match in TOKEN.finditer(header):
        token = match[0].strip()
        gap = "\n\n" in header[previous:match.start() + match[0].index(token[0])]
        previous = match.end()
        if token.startswith("/*"):
            text = comment_text(token)
            title = re.match(r"== (.+?) ==\s*", text)
            if title:
                sections.append((title[1], []))
                text = text[title.end():]
            block = (text, [])
            sections[-1][1].append(block)
        elif not token.startswith(("#if", "#endif", "#include", "#define SPY_H")):
            if gap or block is None:
                block = ("", [])
                sections[-1][1].append(block)
            block[1].append(token)
    return sections if sections[0][1] else sections[1:]


def declarations(sections):
    return [decl for _, blocks in sections for _, decls in blocks for decl in decls]


def functions(decls):
    """Function name -> declaration, for every function the header declares."""
    found = {}
    for decl in decls:
        match = re.match(r"[^(]*?\b(spy_\w+)\s*\(", decl)
        if match and not decl.startswith(("typedef", "#")):
            found[match[1]] = decl
    return found


def callbacks(decls):
    found = {}
    for decl in decls:
        match = re.match(r"typedef [^(]*\(\*(\w+)\)", decl)
        if match:
            found[match[1]] = decl
    return found


def constants(decls):
    """Enumeration constant -> value, with implicit values counted."""
    found = {}
    for decl in decls:
        body = re.search(r"\benum\b[^{]*\{(.*?)\}", decl, re.S)
        if not body:
            continue
        value = -1
        for item in body[1].split(","):
            name, _, given = item.partition("=")
            value = int(given) if given.strip() else value + 1
            found[name.strip()] = value
    return found


def documented(reference):
    """The declarations of the reference's C code blocks, and the blocks no
    prose follows."""
    decls, bare = [], []
    blocks = list(re.finditer(r"```c\n(.*?)```\n", reference, re.S))
    for block in blocks:
        found = [" ".join(m[0].split()) for m in TOKEN.finditer(block[1]) if m[0].strip()]
        decls += found
        rest = reference[block.end():]
        if not re.match(r"\s*[^`#\s]", rest) and not found[0].startswith("typedef struct"):
            bare.append(found[0])
    return decls, bare


MODULE_PROLOGUE = """\
#ifndef SPY_MODULE_H
#define SPY_MODULE_H

#include "spy.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct SPYModuleAPI {
"""

MODULE_EPILOGUE = """\
typedef struct SPYModuleLink { const char *version; const SPYModuleAPI *api; } SPYModuleLink;

#ifdef SPY_SHARED_MODULE
#if defined(_WIN32)
#define SPY_EXPORT __declspec(dllexport)
#elif defined(__GNUC__)
#define SPY_EXPORT __attribute__((visibility("default")))
#else
#define SPY_EXPORT
#endif
extern SPY_EXPORT SPYModuleLink spy_module;
#define SPY_MODULE SPY_EXPORT SPYModuleLink spy_module = {SPY_VERSION, NULL}; SPY_EXPORT
"""


def table(decls, previous):
    """The table's functions: those of the previous table that spy.h still
    declares, in its order, then the new ones in spy.h's order."""
    declared = functions(decls)
    kept = [name for name in re.findall(r"\(\*(spy_\w+)\)\(", previous) if name in declared]
    return kept + [name for name in declared if name not in kept]


def module_header(decls, previous):
    declared, names = functions(decls), table(decls, previous)
    fields = [re.sub(rf"\b{name}\s*\(", f"(*{name})(", " ".join(declared[name].split()), count=1) for name in names]
    return "".join([MODULE_PROLOGUE, *(f"    {field}\n" for field in fields), "} SPYModuleAPI;\n",
                    "#define SPY_MODULE_FUNCTIONS(X) \\\n", " \\\n".join(f"    X({name})" for name in names), "\n\n",
                    MODULE_EPILOGUE, *(f"#define {name} (spy_module.api->{name})\n" for name in names),
                    "#else\n#define SPY_MODULE\n#endif\n\n#ifdef __cplusplus\n}\n#endif\n#endif\n"])


def exported(library):
    """External symbols the library defines, without the Mach-O underscore.
    Names starting with two underscores belong to the implementation (C11
    7.1.3): sanitizer and coverage builds add their runtime's."""
    listing = subprocess.run(["nm", "-gP", library], check=True, text=True, capture_output=True).stdout
    names = set()
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[1] in "TDBSC" and len(fields[1]) == 1:
            name = fields[0]
            names.add(name[1:] if sys.platform == "darwin" and name.startswith("_") else name)
    return {name for name in names if not name.startswith("__")}


def level(version):
    """Releases with the same level are compatible: the major version, with
    0.8 and later 0.x counting as 1, or before 0.8 the minor version."""
    major, minor, _ = version.split(".")
    if major == "0":
        return ("1",) if int(minor) >= 8 else (major, minor)
    return (major,)


def incompatibilities(old, new):
    """What the release's declarations need that the current header lacks."""
    old_decls, new_decls = declarations(parse(old)), declarations(parse(new))
    problems = [f"{name} = {value} changed or removed" for name, value in constants(old_decls).items()
                if constants(new_decls).get(name) != value]
    lines = ['#include "spy.h"']
    for name, decl in functions(old_decls).items():
        lines.append(re.sub(rf"\b{name}\s*\(", f"(*abi_{name})(", decl, count=1)[:-1] + f" = {name};")
    for name, decl in callbacks(old_decls).items():
        lines.append(decl.replace(f"(*{name})", f"(*abi_{name})", 1))
        lines.append(f'_Static_assert(_Generic((abi_{name})0, {name}: 1, default: 0), "{name}");')
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp, "abi.c")
        source.write_text("\n".join(lines) + "\n")
        compiler = os.environ.get("CC", "cc").split()
        result = subprocess.run([*compiler, "-std=c11", "-Werror", "-fsyntax-only", f"-I{ROOT}", str(source)],
                                text=True, capture_output=True)
    for line in result.stderr.splitlines():
        match = re.search(r"abi\.c:(\d+):\d+: error: (.*)", line)
        if match:
            problems.append(f"{lines[int(match[1]) - 1]}: {match[2]}")
    if result.returncode and not problems:
        problems.append(result.stderr.strip())
    return problems


def git(*args):
    """The release history is a prerequisite: without it the check fails."""
    result = subprocess.run(["git", *args], cwd=ROOT, text=True, capture_output=True)
    if result.returncode:
        sys.exit(f"check-api needs the git history with release tags: {result.stderr.strip()}")
    return result.stdout


def check(library):
    header = (ROOT / "spy.h").read_text()
    sections = parse(header)
    decls = declarations(sections)
    listed, bare = documented(REFERENCE.read_text())
    declared = [" ".join(decl.split()) for decl in decls]
    errors = [f"docs/api.md lacks {decl}" for decl in declared if decl not in listed]
    errors += [f"docs/api.md declares {decl}, which spy.h does not" for decl in listed if decl not in declared]
    errors += [f"docs/api.md does not describe {decl}" for decl in bare]
    module = MODULE.read_text() if MODULE.exists() else ""
    if module != module_header(decls, module):
        errors.append("spy-module.h is stale; run make module-header")
    exports = exported(library)
    errors += [f"{library} does not define {name}" for name in sorted(functions(decls).keys() - exports)]
    errors += [f"{library} exports {name}, which spy.h does not declare" for name in sorted(exports - functions(decls).keys())]
    tag = git("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*", "HEAD").strip()
    old = git("show", f"{tag}:spy.h")
    version = (ROOT / "VERSION").read_text().strip()
    problems = incompatibilities(old, header)
    # A release before native modules has no table to keep.
    released = git("ls-tree", "--name-only", tag, "spy-module.h").strip()
    old_table = table(declarations(parse(old)), git("show", f"{tag}:spy-module.h")) if released else []
    if table(decls, module)[:len(old_table)] != old_table:
        problems.append(f"the native-module table no longer begins with {tag}'s")
    if problems and level(version) == level(tag[1:]):
        errors += [f"incompatible with {tag} without a new {'minor' if len(level(version)) == 2 else 'major'} version: {p}"
                   for p in problems]
    if errors:
        sys.exit("\n".join(errors))
    print(f"C API: {len(functions(decls))} functions documented and exported, compatible with {tag}"
          + (f" except {len(problems)} changes allowed by {version}" if problems else ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", metavar="LIB")
    args = parser.parse_args()
    if args.check:
        check(args.check)
    else:
        decls = declarations(parse((ROOT / "spy.h").read_text()))
        MODULE.write_text(module_header(decls, MODULE.read_text() if MODULE.exists() else ""))


if __name__ == "__main__":
    main()
