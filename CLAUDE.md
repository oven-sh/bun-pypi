# Bun PyPI Package

This is a Python package that redistributes official Bun binaries via PyPI, making Bun installable via `pip`, `uv`, or `pipx`.

## Project Structure

```
bun_pypi/
├── src/bun/                  # Python package source
│   ├── __init__.py           # Exports find_bun_bin()
│   ├── __main__.py           # CLI entry point for `python -m bun`
│   ├── _find_bun.py          # Logic to locate the bun binary
│   └── py.typed              # PEP 561 type marker
├── scripts/
│   ├── hatch_build.py        # Hatch build hook - downloads & bundles binary
│   └── build.sh              # Script to build all platform wheels
├── tests/                    # Pytest test suite
│   ├── test_hatch_build.py   # Tests for build hook logic
│   └── test_find_bun.py      # Tests for binary finding logic
├── .github/workflows/
│   ├── ci.yml                # Lint, test, build on push/PR
│   ├── build.yml             # Full release build workflow
│   └── check-version.yml     # Hourly check for new Bun releases
├── pyproject.toml            # Package metadata, build config, tool config
├── README.md                 # User-facing documentation
└── LICENSE                   # MIT license
```

## Development Commands

```bash
# Run linter (no install needed - uses uvx)
uvx ruff check .

# Run formatter check
uvx ruff format --check .

# Auto-fix lint issues
uvx ruff check --fix .

# Format code
uvx ruff format .

# Run tests (requires dev dependencies)
uv sync --dev
uv run pytest -v

# Build sdist
uv build --sdist

# Build wheel for current platform
uv build --wheel

# Build wheel for specific platform (cross-compile)
BUN_ARCHIVE_TARGET=bun-linux-x64.zip uv build --wheel
BUN_ARCHIVE_TARGET=bun-darwin-aarch64.zip uv build --wheel
BUN_ARCHIVE_TARGET=bun-windows-x64.zip uv build --wheel

# Build all platform wheels
./scripts/build.sh
```

## Key Concepts

### Platform Detection

The build hook (`scripts/hatch_build.py`) detects the target platform:

1. **OS**: darwin (macOS), linux, windows
2. **Architecture**: x64 (x86_64/amd64), aarch64 (arm64)
3. **libc**: glibc (default) or musl (Alpine Linux)
4. **CPU features**: AVX2 support (x64 only)

### Archive Naming Convention

Bun releases use this naming pattern:
- `bun-{os}-{arch}.zip` - Standard build
- `bun-{os}-{arch}-baseline.zip` - For older CPUs without AVX2
- `bun-{os}-{arch}-musl.zip` - For Alpine/musl Linux
- `bun-{os}-{arch}-musl-baseline.zip` - Alpine without AVX2

### Wheel Tags

Each archive maps to a Python wheel platform tag:
- `py3-none-macosx_11_0_arm64` - macOS ARM64
- `py3-none-macosx_10_14_x86_64` - macOS x64
- `py3-none-manylinux_2_17_x86_64` - Linux glibc x64
- `py3-none-manylinux_2_17_aarch64` - Linux glibc ARM64
- `py3-none-musllinux_1_1_x86_64` - Linux musl x64
- `py3-none-musllinux_1_1_aarch64` - Linux musl ARM64
- `py3-none-win_amd64` - Windows x64

### Environment Variables

- `BUN_ARCHIVE_TARGET` - Override platform detection (for cross-compilation)
- `BUN_VERSION` - Override version (defaults to pyproject.toml version)

## Updating Bun Version

1. Update `version` in `pyproject.toml`
2. The GitHub Action `check-version.yml` does this automatically every hour

## Code Style

- Python 3.10+ required
- Ruff for linting and formatting
- Type hints required (py.typed marker present)
- Use `from __future__ import annotations` in all files

## Testing

Tests use pytest with mocking for platform-specific behavior:
- `test_hatch_build.py` - Tests platform detection, AVX2 detection, archive resolution
- `test_find_bun.py` - Tests binary location logic

Run with: `uv run pytest -v`
