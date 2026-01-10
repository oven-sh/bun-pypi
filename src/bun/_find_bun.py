from __future__ import annotations

import os
import sysconfig


def find_bun_bin() -> str:
    """Return the bun binary path."""
    bun_exe = "bun" + (sysconfig.get_config_var("EXE") or "")

    path = os.path.join(sysconfig.get_path("scripts") or "", bun_exe)
    if os.path.isfile(path):
        return path

    user_scheme = sysconfig.get_preferred_scheme("user")
    path = os.path.join(sysconfig.get_path("scripts", scheme=user_scheme) or "", bun_exe)
    if os.path.isfile(path):
        return path

    # Search in `bin` adjacent to package root (as created by `pip install --target`).
    pkg_root = os.path.dirname(os.path.dirname(__file__))
    target_path = os.path.join(pkg_root, "bin", bun_exe)
    if os.path.isfile(target_path):
        return target_path

    raise FileNotFoundError(path)
