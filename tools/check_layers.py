"""Checks that code in src/ uses only its own folder and the ones below it, and that both places name the same version.
See docs/ARCHITECTURE.md.

    python tools/check_layers.py          says what is wrong, and ends with 1 if anything is
    python tools/check_layers.py --graph  prints which folder uses which
"""
import pathlib
import re
import sys

# From the lowest to the highest.
LAYERS = ["graphics", "platform", "game", "models", "schematic", "editor", "world", "render", "app", "cli"]
# Files beside the folders: what everyone may use, and the entry, which may use everything.
SHARED, ENTRY = "error.blood", "main.blood"

SRC = pathlib.Path(__file__).resolve().parent.parent / "src"


def code(path):
    """The text of a file without its comments."""
    return "\n".join(line.split("//")[0] if line.lstrip().startswith("//") else line for line in path.read_text(encoding="utf-8").splitlines())


def main():
    wrong, home, uses = [], {}, {}
    files = [p for p in sorted(SRC.rglob("*.blood")) if not p.name.endswith("_tests.blood")]
    for p in files:
        parts = p.relative_to(SRC).parts
        if len(parts) == 1:
            if p.name not in (SHARED, ENTRY):
                wrong.append(f"src/{p.name}: belongs into one of the folders {', '.join(LAYERS)}")
            continue
        if parts[0] not in LAYERS:
            wrong.append(f"src/{'/'.join(parts)}: {parts[0]} is no layer; add it to tools/check_layers.py")
            continue
        found = re.search(r"^namespace clot\.(\w+)$", code(p), re.M)
        if not found or found.group(1) not in (p.stem, parts[0]):
            wrong.append(f"src/{'/'.join(parts)}: its namespace should be clot.{p.stem}")
            continue
        home[found.group(1)] = parts[0]
    for p in files:
        folder = p.relative_to(SRC).parts[0]
        if folder not in LAYERS:
            continue
        for number, line in enumerate(code(p).splitlines(), 1):
            for name in re.findall(r"\bclot\.([a-z]\w*)\b", line):
                other = home.get(name)
                if other is None or other == folder:
                    continue
                uses.setdefault(folder, set()).add(other)
                if LAYERS.index(other) > LAYERS.index(folder):
                    wrong.append(f"{p.relative_to(SRC.parent).as_posix()}:{number}: {folder} may not use {other} (clot.{name})")
    named = [re.search(pattern, (SRC.parent / name).read_text(encoding="utf-8")).group(1) for name, pattern in (("package.blood", r'version: "([^"]+)"'), ("src/error.blood", r'VERSION: str = "([^"]+)"'))]
    if named[0] != named[1]:
        wrong.append(f"package.blood is version {named[0]} and src/error.blood {named[1]}")
    if "--graph" in sys.argv:
        for folder in LAYERS:
            print(f"{folder:10} {' '.join(o for o in LAYERS if o in uses.get(folder, ()))}")
    for w in wrong:
        print(w)
    if not wrong:
        print(f"ok: {len(files)} files in {len(LAYERS)} layers")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
