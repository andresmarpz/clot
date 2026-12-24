"""Builds and tests Clot with the right compiler and settings, on Windows, macOS and Linux.

    python tools/dev.py build            the program, clot or clot.exe in the folder of the project
    python tools/dev.py test [ARGS...]   the tests; ARGS go to `blood test`, such as -k "after many edits"
    python tools/dev.py page             puts web/live.html into the program, by way of src/app/page.blood
    python tools/dev.py check            layers, the page, tests and a build: what CI does
    python tools/dev.py blood ARGS...    any other command of Blood
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WINDOWS = os.name == "nt"


def settings():
    """The compiler and the environment that it needs."""
    env = dict(os.environ)
    version = re.search(r'toolchain: "([^"]+)"', (ROOT / "package.blood").read_text(encoding="utf-8")).group(1)
    blood = shutil.which("blood")
    if WINDOWS:
        programs = pathlib.Path(env.get("LOCALAPPDATA", "")) / "Programs"
        # Where the installer puts a version that is kept apart from others.
        own = programs / ("Blood-" + version) / "bin" / "blood.exe"
        if own.is_file():
            blood = str(own)
        clangs = sorted(programs.glob("LLVM*/bin/clang.exe")) + [pathlib.Path(env.get("ProgramFiles", "")) / "LLVM/bin/clang.exe"]
        if "BLOOD_CC" not in env and not shutil.which("clang"):
            for clang in clangs:
                if clang.is_file():
                    env["BLOOD_CC"] = str(clang)
                    break
        if "BLOOD_CC" in env:
            env["PATH"] = str(pathlib.Path(env["BLOOD_CC"]).parent) + os.pathsep + env["PATH"]
        # The part of the C runtime that Windows doesn't bring goes into the program. See CONTRIBUTING.md.
        env["LINK"] = "libcmt.lib libvcruntime.lib /NODEFAULTLIB:libucrt.lib"
    if not blood:
        sys.exit("Blood %s is needed: see CONTRIBUTING.md" % version)
    return blood, env


def page():
    """The page of the live view as Blood has to have it."""
    text = (ROOT / "web" / "live.html").read_text(encoding="utf-8")
    # Between these marks Blood takes a text as it is.
    marks = "#"
    while '"' + marks in text:
        marks += "#"
    note = "/// The page of the live view, made from web/live.html by `tools/dev.py page`. Change it there.\n"
    return note + "namespace clot.page\n\npub const PAGE: str = r" + marks + '"' + text + '"' + marks + "\n"


def main(args):
    if not args or args[0] not in ("build", "test", "page", "check", "blood"):
        print(__doc__.strip())
        return 2
    made = ROOT / "src" / "app" / "page.blood"
    if args[0] == "page":
        made.write_text(page(), encoding="utf-8", newline="\n")
        return 0
    if args[0] == "check" and made.read_text(encoding="utf-8") != page():
        print("src/app/page.blood is not web/live.html any more: python tools/dev.py page")
        return 1
    blood, env = settings()
    # The longest test takes a minute if the computer is busy with something else.
    env.setdefault("BLOOD_TEST_TIMEOUT_MS", "180000")

    def run(*command):
        print("+", " ".join(command[1:]), flush=True)
        return subprocess.run(command, cwd=ROOT, env=env).returncode

    build = (blood, "build", "clot.main", "-o", "clot.exe" if WINDOWS else "clot")
    if args[0] == "build":
        return run(*build)
    if args[0] == "test":
        return run(blood, "test", *args[1:])
    if args[0] == "blood":
        return run(blood, *args[1:])
    return run(sys.executable, str(ROOT / "tools" / "check_layers.py")) or run(blood, "test") or run(*build)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
