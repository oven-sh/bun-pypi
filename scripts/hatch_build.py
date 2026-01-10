from __future__ import annotations

import os
import platform
import struct
import subprocess
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

# Bun binary archive names mapped to Python wheel tags
# Format: bun-{os}-{arch}[-variant].zip
# Variants: baseline (older CPUs without AVX2), musl (Alpine Linux)
BINARY_TO_TAG: dict[str, str] = {
    # macOS
    "bun-darwin-aarch64.zip": "py3-none-macosx_11_0_arm64",
    "bun-darwin-x64.zip": "py3-none-macosx_10_14_x86_64",
    "bun-darwin-x64-baseline.zip": "py3-none-macosx_10_14_x86_64",
    # Linux glibc
    "bun-linux-aarch64.zip": "py3-none-manylinux_2_17_aarch64",
    "bun-linux-x64.zip": "py3-none-manylinux_2_17_x86_64",
    "bun-linux-x64-baseline.zip": "py3-none-manylinux_2_17_x86_64",
    # Linux musl (Alpine)
    "bun-linux-aarch64-musl.zip": "py3-none-musllinux_1_1_aarch64",
    "bun-linux-x64-musl.zip": "py3-none-musllinux_1_1_x86_64",
    "bun-linux-x64-musl-baseline.zip": "py3-none-musllinux_1_1_x86_64",
    # Windows
    "bun-windows-x64.zip": "py3-none-win_amd64",
    "bun-windows-x64-baseline.zip": "py3-none-win_amd64",
}


def _has_avx2() -> bool:
    """
    Detect if the CPU supports AVX2 instructions.

    Returns True if AVX2 is supported, False otherwise.
    Only relevant for x86_64 architecture.
    """
    arch = platform.machine().lower()
    if arch not in {"x86_64", "amd64"}:
        # AVX2 is x86_64-only, other archs don't need baseline
        return True

    system = platform.system().lower()

    if system == "linux":
        # Check /proc/cpuinfo for avx2 flag
        try:
            with open("/proc/cpuinfo") as f:
                cpuinfo = f.read()
                return "avx2" in cpuinfo
        except OSError:
            pass

    elif system == "darwin":
        # Use sysctl on macOS
        try:
            result = subprocess.run(
                ["sysctl", "-n", "hw.optional.avx2_0"],
                capture_output=True,
                text=True,
                check=False,
            )
            return result.stdout.strip() == "1"
        except OSError:
            pass

    elif system == "windows":
        # Use kernel32 to check CPU features
        try:
            import ctypes

            # Check if we're on 64-bit Python
            if struct.calcsize("P") != 8:
                return False

            # Windows 7+ has IsProcessorFeaturePresent
            # PF_AVX2_INSTRUCTIONS_AVAILABLE = 40
            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            return bool(kernel32.IsProcessorFeaturePresent(40))
        except (OSError, AttributeError):
            pass

    # Default to baseline (False) if we can't detect
    # This is safer - baseline works on all CPUs
    return False


def _detect_platform() -> tuple[str, str, bool]:
    """Detect the platform, architecture, and whether it's musl-based."""
    system = platform.system().lower()
    os_name = {
        "darwin": "darwin",
        "linux": "linux",
        "windows": "windows",
    }.get(system)
    if not os_name:
        msg = f"Unsupported OS: {system}"
        raise RuntimeError(msg)

    arch = platform.machine().lower()
    if arch in {"x86_64", "amd64"}:
        arch = "x64"
    elif arch in {"aarch64", "arm64"}:
        arch = "aarch64"
    else:
        msg = f"Unsupported architecture: {arch}"
        raise RuntimeError(msg)

    # Detect musl vs glibc on Linux
    is_musl = False
    if os_name == "linux":
        try:
            result = subprocess.run(
                ["ldd", "--version"],
                capture_output=True,
                text=True,
                check=False,
            )
            if "musl" in result.stdout.lower() or "musl" in result.stderr.lower():
                is_musl = True
        except OSError:
            # If we can't detect, assume glibc
            pass

    return os_name, arch, is_musl


def _download_bun_bin(directory: Path, version: str, archive_name: str) -> Path:
    """Download and extract the bun binary from the given archive."""
    if archive_name not in BINARY_TO_TAG:
        msg = f"Unsupported binary: {archive_name}"
        raise ValueError(msg)

    url = f"https://github.com/oven-sh/bun/releases/download/bun-v{version}/{archive_name}"

    zip_path = directory / archive_name
    with urllib.request.urlopen(url) as resp, zip_path.open("wb") as out_file:
        out_file.write(resp.read())

    # Bun zips contain a directory with the binary inside
    # e.g., bun-darwin-aarch64/bun
    with zipfile.ZipFile(zip_path, "r") as zf:
        for fname in zf.namelist():
            basename = os.path.basename(fname)
            if basename in ("bun", "bun.exe"):
                extracted_path = directory / basename
                with extracted_path.open("wb") as out_file:
                    out_file.write(zf.read(fname))
                # Make executable on Unix
                if basename == "bun":
                    extracted_path.chmod(0o755)
                return extracted_path

    msg = "Binary 'bun' not found in archive."
    raise FileNotFoundError(msg)


def _resolve_bun_archive_name() -> str:
    """Determine the appropriate bun archive name for the current platform."""
    if "BUN_ARCHIVE_TARGET" in os.environ:
        return os.environ["BUN_ARCHIVE_TARGET"]

    os_name, arch, is_musl = _detect_platform()

    # Build the archive name with appropriate suffixes
    # Order matters: musl comes before baseline in the filename
    # e.g., bun-linux-x64-musl-baseline.zip
    suffixes: list[str] = []

    if os_name == "linux" and is_musl:
        suffixes.append("musl")

    # Only x64 has baseline variants (for CPUs without AVX2)
    if arch == "x64" and not _has_avx2():
        suffixes.append("baseline")

    if suffixes:
        return f"bun-{os_name}-{arch}-{'-'.join(suffixes)}.zip"
    return f"bun-{os_name}-{arch}.zip"


class CustomHook(BuildHookInterface):
    """Hatch build hook that downloads and bundles the bun binary."""

    def initialize(self, _version: str, build_data: dict[str, Any]) -> None:
        """Download the bun binary and add it to the build."""
        if self.target_name == "sdist":
            return

        archive_name = _resolve_bun_archive_name()
        bun = _download_bun_bin(
            Path(self.directory),
            os.environ.get("BUN_VERSION", self.metadata.version),
            archive_name,
        )
        build_data["tag"] = BINARY_TO_TAG[archive_name]
        build_data["shared_scripts"][str(bun.absolute())] = f"src/{bun.name}"

    def finalize(
        self,
        _version: str,
        _build_data: dict[str, Any],
        _artifact_path: str,
    ) -> None:
        """Clean up downloaded files after build."""
        if self.target_name == "sdist":
            return
        build = Path(self.directory)
        (build / "bun").unlink(missing_ok=True)
        (build / "bun.exe").unlink(missing_ok=True)
        for f in build.glob("*.zip"):
            f.unlink(missing_ok=True)
