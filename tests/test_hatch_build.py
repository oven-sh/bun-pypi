"""Tests for the hatch build hook."""

from __future__ import annotations

from unittest.mock import mock_open, patch

import pytest
from hatch_build import (
    BINARY_TO_TAG,
    _detect_platform,
    _has_avx2,
    _resolve_bun_archive_name,
)


class TestBinaryToTag:
    """Tests for the BINARY_TO_TAG mapping."""

    def test_all_archives_have_valid_tags(self) -> None:
        """All archive names should map to valid wheel tags."""
        for archive, tag in BINARY_TO_TAG.items():
            assert archive.startswith("bun-")
            assert archive.endswith(".zip")
            assert tag.startswith("py3-none-")

    def test_expected_platforms_present(self) -> None:
        """All expected platforms should be present."""
        expected = [
            "bun-darwin-aarch64.zip",
            "bun-darwin-x64.zip",
            "bun-linux-aarch64.zip",
            "bun-linux-x64.zip",
            "bun-linux-aarch64-musl.zip",
            "bun-linux-x64-musl.zip",
            "bun-windows-x64.zip",
        ]
        for archive in expected:
            assert archive in BINARY_TO_TAG


class TestDetectPlatform:
    """Tests for _detect_platform function."""

    def test_linux_x64_glibc(self) -> None:
        """Test Linux x64 with glibc detection."""
        with (
            patch("platform.system", return_value="Linux"),
            patch("platform.machine", return_value="x86_64"),
            patch("subprocess.run") as mock_run,
        ):
            mock_run.return_value.stdout = "ldd (GNU libc) 2.31"
            mock_run.return_value.stderr = ""
            os_name, arch, is_musl = _detect_platform()
            assert os_name == "linux"
            assert arch == "x64"
            assert is_musl is False

    def test_linux_x64_musl(self) -> None:
        """Test Linux x64 with musl detection."""
        with (
            patch("platform.system", return_value="Linux"),
            patch("platform.machine", return_value="x86_64"),
            patch("subprocess.run") as mock_run,
        ):
            mock_run.return_value.stdout = ""
            mock_run.return_value.stderr = "musl libc"
            os_name, arch, is_musl = _detect_platform()
            assert os_name == "linux"
            assert arch == "x64"
            assert is_musl is True

    def test_linux_aarch64(self) -> None:
        """Test Linux aarch64 detection."""
        with (
            patch("platform.system", return_value="Linux"),
            patch("platform.machine", return_value="aarch64"),
            patch("subprocess.run") as mock_run,
        ):
            mock_run.return_value.stdout = "ldd (GNU libc) 2.31"
            mock_run.return_value.stderr = ""
            os_name, arch, is_musl = _detect_platform()
            assert os_name == "linux"
            assert arch == "aarch64"
            assert is_musl is False

    def test_darwin_arm64(self) -> None:
        """Test macOS ARM64 detection."""
        with (
            patch("platform.system", return_value="Darwin"),
            patch("platform.machine", return_value="arm64"),
        ):
            os_name, arch, is_musl = _detect_platform()
            assert os_name == "darwin"
            assert arch == "aarch64"
            assert is_musl is False

    def test_darwin_x64(self) -> None:
        """Test macOS x64 detection."""
        with (
            patch("platform.system", return_value="Darwin"),
            patch("platform.machine", return_value="x86_64"),
        ):
            os_name, arch, is_musl = _detect_platform()
            assert os_name == "darwin"
            assert arch == "x64"
            assert is_musl is False

    def test_windows_x64(self) -> None:
        """Test Windows x64 detection."""
        with (
            patch("platform.system", return_value="Windows"),
            patch("platform.machine", return_value="AMD64"),
        ):
            os_name, arch, is_musl = _detect_platform()
            assert os_name == "windows"
            assert arch == "x64"
            assert is_musl is False

    def test_unsupported_os_raises(self) -> None:
        """Test that unsupported OS raises RuntimeError."""
        with (
            patch("platform.system", return_value="FreeBSD"),
            pytest.raises(RuntimeError, match="Unsupported OS"),
        ):
            _detect_platform()

    def test_unsupported_arch_raises(self) -> None:
        """Test that unsupported architecture raises RuntimeError."""
        with (
            patch("platform.system", return_value="Linux"),
            patch("platform.machine", return_value="armv7l"),
            pytest.raises(RuntimeError, match="Unsupported architecture"),
        ):
            _detect_platform()


class TestHasAvx2:
    """Tests for _has_avx2 function."""

    def test_non_x64_returns_true(self) -> None:
        """Non-x64 architectures should return True (no baseline needed)."""
        with patch("platform.machine", return_value="aarch64"):
            assert _has_avx2() is True

        with patch("platform.machine", return_value="arm64"):
            assert _has_avx2() is True

    def test_linux_with_avx2(self) -> None:
        """Linux x64 with AVX2 should return True."""
        cpuinfo = "flags: fpu vme de pse tsc msr pae mce avx avx2 bmi1 bmi2"
        with (
            patch("platform.machine", return_value="x86_64"),
            patch("platform.system", return_value="Linux"),
            patch("builtins.open", mock_open(read_data=cpuinfo)),
        ):
            assert _has_avx2() is True

    def test_linux_without_avx2(self) -> None:
        """Linux x64 without AVX2 should return False."""
        cpuinfo = "flags: fpu vme de pse tsc msr pae mce avx sse4_2"
        with (
            patch("platform.machine", return_value="x86_64"),
            patch("platform.system", return_value="Linux"),
            patch("builtins.open", mock_open(read_data=cpuinfo)),
        ):
            assert _has_avx2() is False

    def test_darwin_with_avx2(self) -> None:
        """macOS x64 with AVX2 should return True."""
        with (
            patch("platform.machine", return_value="x86_64"),
            patch("platform.system", return_value="Darwin"),
            patch("subprocess.run") as mock_run,
        ):
            mock_run.return_value.stdout = "1"
            assert _has_avx2() is True

    def test_darwin_without_avx2(self) -> None:
        """macOS x64 without AVX2 should return False."""
        with (
            patch("platform.machine", return_value="x86_64"),
            patch("platform.system", return_value="Darwin"),
            patch("subprocess.run") as mock_run,
        ):
            mock_run.return_value.stdout = "0"
            assert _has_avx2() is False

    def test_detection_failure_returns_false(self) -> None:
        """If detection fails, should return False (safe default)."""
        with (
            patch("platform.machine", return_value="x86_64"),
            patch("platform.system", return_value="Linux"),
            patch("builtins.open", side_effect=OSError("No such file")),
        ):
            assert _has_avx2() is False


class TestResolveBunArchiveName:
    """Tests for _resolve_bun_archive_name function."""

    def test_env_override(self) -> None:
        """BUN_ARCHIVE_TARGET env var should override detection."""
        with patch.dict("os.environ", {"BUN_ARCHIVE_TARGET": "bun-custom.zip"}):
            assert _resolve_bun_archive_name() == "bun-custom.zip"

    def test_linux_x64_glibc_with_avx2(self) -> None:
        """Linux x64 glibc with AVX2 should return standard archive."""
        with (
            patch("hatch_build._detect_platform", return_value=("linux", "x64", False)),
            patch("hatch_build._has_avx2", return_value=True),
            patch.dict("os.environ", {}, clear=True),
        ):
            assert _resolve_bun_archive_name() == "bun-linux-x64.zip"

    def test_linux_x64_glibc_without_avx2(self) -> None:
        """Linux x64 glibc without AVX2 should return baseline archive."""
        with (
            patch("hatch_build._detect_platform", return_value=("linux", "x64", False)),
            patch("hatch_build._has_avx2", return_value=False),
            patch.dict("os.environ", {}, clear=True),
        ):
            assert _resolve_bun_archive_name() == "bun-linux-x64-baseline.zip"

    def test_linux_x64_musl_with_avx2(self) -> None:
        """Linux x64 musl with AVX2 should return musl archive."""
        with (
            patch("hatch_build._detect_platform", return_value=("linux", "x64", True)),
            patch("hatch_build._has_avx2", return_value=True),
            patch.dict("os.environ", {}, clear=True),
        ):
            assert _resolve_bun_archive_name() == "bun-linux-x64-musl.zip"

    def test_linux_x64_musl_without_avx2(self) -> None:
        """Linux x64 musl without AVX2 should return musl-baseline archive."""
        with (
            patch("hatch_build._detect_platform", return_value=("linux", "x64", True)),
            patch("hatch_build._has_avx2", return_value=False),
            patch.dict("os.environ", {}, clear=True),
        ):
            assert _resolve_bun_archive_name() == "bun-linux-x64-musl-baseline.zip"

    def test_linux_aarch64(self) -> None:
        """Linux aarch64 should return aarch64 archive (no baseline variant)."""
        with (
            patch("hatch_build._detect_platform", return_value=("linux", "aarch64", False)),
            patch("hatch_build._has_avx2", return_value=True),
            patch.dict("os.environ", {}, clear=True),
        ):
            assert _resolve_bun_archive_name() == "bun-linux-aarch64.zip"

    def test_darwin_aarch64(self) -> None:
        """macOS ARM64 should return darwin-aarch64 archive."""
        with (
            patch("hatch_build._detect_platform", return_value=("darwin", "aarch64", False)),
            patch("hatch_build._has_avx2", return_value=True),
            patch.dict("os.environ", {}, clear=True),
        ):
            assert _resolve_bun_archive_name() == "bun-darwin-aarch64.zip"

    def test_darwin_x64_without_avx2(self) -> None:
        """macOS x64 without AVX2 should return baseline archive."""
        with (
            patch("hatch_build._detect_platform", return_value=("darwin", "x64", False)),
            patch("hatch_build._has_avx2", return_value=False),
            patch.dict("os.environ", {}, clear=True),
        ):
            assert _resolve_bun_archive_name() == "bun-darwin-x64-baseline.zip"

    def test_windows_x64_with_avx2(self) -> None:
        """Windows x64 with AVX2 should return standard archive."""
        with (
            patch("hatch_build._detect_platform", return_value=("windows", "x64", False)),
            patch("hatch_build._has_avx2", return_value=True),
            patch.dict("os.environ", {}, clear=True),
        ):
            assert _resolve_bun_archive_name() == "bun-windows-x64.zip"

    def test_windows_x64_without_avx2(self) -> None:
        """Windows x64 without AVX2 should return baseline archive."""
        with (
            patch("hatch_build._detect_platform", return_value=("windows", "x64", False)),
            patch("hatch_build._has_avx2", return_value=False),
            patch.dict("os.environ", {}, clear=True),
        ):
            assert _resolve_bun_archive_name() == "bun-windows-x64-baseline.zip"
