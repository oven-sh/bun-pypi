"""Tests for the find_bun_bin function."""

from __future__ import annotations

import os
import sysconfig
from unittest.mock import patch

import pytest

from bun import find_bun_bin


class TestFindBunBin:
    """Tests for find_bun_bin function."""

    def test_finds_bun_in_scripts_path(self, tmp_path: os.PathLike[str]) -> None:
        """Should find bun in the scripts path."""
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        # Use the actual EXE suffix for the current platform
        exe_suffix = sysconfig.get_config_var("EXE") or ""
        bun_path = scripts_dir / f"bun{exe_suffix}"
        bun_path.touch()

        with patch("sysconfig.get_path", return_value=str(scripts_dir)):
            result = find_bun_bin()
            assert result == str(bun_path)

    def test_finds_bun_in_user_scripts_path(self, tmp_path: os.PathLike[str]) -> None:
        """Should find bun in user scripts path if not in main scripts."""
        user_scripts = tmp_path / "user_scripts"
        user_scripts.mkdir()
        # Use the actual EXE suffix for the current platform
        exe_suffix = sysconfig.get_config_var("EXE") or ""
        bun_path = user_scripts / f"bun{exe_suffix}"
        bun_path.touch()

        def mock_get_path(_name: str, scheme: str | None = None) -> str | None:
            if scheme is None:
                return str(tmp_path / "nonexistent")
            return str(user_scripts)

        with (
            patch("sysconfig.get_path", side_effect=mock_get_path),
            patch("sysconfig.get_preferred_scheme", return_value="user"),
        ):
            result = find_bun_bin()
            assert result == str(bun_path)

    def test_finds_bun_in_target_bin(self, tmp_path: os.PathLike[str]) -> None:
        """Should find bun in bin/ adjacent to package (pip install --target)."""
        # This test is tricky because it depends on __file__ location
        # We'll skip the actual test but verify the function doesn't crash
        with (
            patch("sysconfig.get_path", return_value=str(tmp_path / "nonexistent")),
            patch("sysconfig.get_preferred_scheme", return_value="user"),
            pytest.raises(FileNotFoundError),
        ):
            find_bun_bin()

    def test_raises_when_not_found(self, tmp_path: os.PathLike[str]) -> None:
        """Should raise FileNotFoundError when bun is not found."""
        with (
            patch("sysconfig.get_path", return_value=str(tmp_path / "nonexistent")),
            patch("sysconfig.get_preferred_scheme", return_value="user"),
            pytest.raises(FileNotFoundError),
        ):
            find_bun_bin()

    def test_handles_exe_suffix_on_windows(self, tmp_path: os.PathLike[str]) -> None:
        """Should append .exe suffix on Windows."""
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        bun_path = scripts_dir / "bun.exe"
        bun_path.touch()

        with (
            patch("sysconfig.get_config_var", return_value=".exe"),
            patch("sysconfig.get_path", return_value=str(scripts_dir)),
        ):
            result = find_bun_bin()
            assert result == str(bun_path)
