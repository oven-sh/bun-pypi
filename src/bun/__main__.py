from __future__ import annotations

import os
import sys
from typing import NoReturn

from bun import find_bun_bin


def _detect_virtualenv() -> str:
    """Find the virtual environment path for the current Python executable."""
    # If it's already set, then just use it
    value = os.getenv("VIRTUAL_ENV")
    if value:
        return value

    # Otherwise, check if we're in a venv
    venv_marker = os.path.join(sys.prefix, "pyvenv.cfg")

    if os.path.exists(venv_marker):
        return sys.prefix

    return ""


def _run() -> NoReturn:
    """Run the bun binary with the given arguments."""
    bun = os.fsdecode(find_bun_bin())

    env = os.environ.copy()
    venv = _detect_virtualenv()
    if venv:
        env.setdefault("VIRTUAL_ENV", venv)

    if sys.platform == "win32":
        import subprocess

        completed_process = subprocess.run([bun, *sys.argv[1:]], env=env)
        sys.exit(completed_process.returncode)
    else:
        os.execvpe(bun, [bun, *sys.argv[1:]], env=env)


def _run_bunx() -> NoReturn:
    """Run bunx (bun x) command."""
    bun = os.fsdecode(find_bun_bin())

    env = os.environ.copy()
    venv = _detect_virtualenv()
    if venv:
        env.setdefault("VIRTUAL_ENV", venv)

    # bunx is equivalent to "bun x"
    args = [bun, "x", *sys.argv[1:]]

    if sys.platform == "win32":
        import subprocess

        completed_process = subprocess.run(args, env=env)
        sys.exit(completed_process.returncode)
    else:
        os.execvpe(bun, args, env=env)


if __name__ == "__main__":
    _run()
