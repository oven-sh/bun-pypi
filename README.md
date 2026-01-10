# Bun

Distribution of [Bun](https://bun.com) for PyPI.

Bun is an all-in-one JavaScript runtime & toolkit designed for speed, with a bundler, test runner, and Node.js-compatible package manager.

> **Note:** This package is not yet published to PyPI. See [Publishing](#publishing) for details.

## Installation

```bash
pip install bun
```

```bash
uv add bun
```

## Usage

### Command Line

You can invoke Bun CLI directly via `uv` or `pipx`:

```bash
uvx bun --version
```

```bash
pipx run bun --version
```

Or after installing:

```bash
bun --version
bun run script.js
bun install
bunx cowsay "Hello from Bun!"
```

### Python API

```python
import bun

# Get the path to the Bun executable
bun_bin = bun.find_bun_bin()
```

### Using with subprocess

```python
import subprocess
import bun

result = subprocess.run(
    [bun.find_bun_bin(), "run", "script.js"],
    capture_output=True,
    text=True
)
print(result.stdout)
```

## Platform Support

This package provides Bun binaries for:

- macOS (`x86_64`, `arm64`)
- Linux glibc (`x86_64`, `arm64`)
- Linux musl/Alpine (`x86_64`, `arm64`)
- Windows (`x86_64`)

The appropriate binary for your platform will be installed automatically.

## Why?

This package makes it easy to:

- Use Bun in Python-based CI/CD pipelines
- Include Bun as a dependency in Python projects that need JavaScript tooling
- Run Bun commands from Python scripts
- Ensure consistent Bun versions across different environments

## Publishing

This package is not yet published to PyPI. To publish:

1. Set up PyPI trusted publishing for this repository
2. Uncomment the `publish` job in `.github/workflows/build.yml`
3. Create a GitHub release with a tag like `v1.3.5`

The build workflow will automatically build wheels for all platforms and publish to PyPI.

## License

MIT

This repository redistributes official Bun binaries to make them easily installable via pip/uv/etc.
