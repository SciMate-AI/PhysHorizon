# Installation

## Install the Python package

Python 3.9 or newer is required. The Python core has no third-party runtime
dependencies. Linux and macOS are initial Lean setup targets. The Python core
can run on Windows; use WSL for the documented full verification setup.

Install the published package from [PyPI](https://pypi.org/project/physhorizon/):

```sh
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install physhorizon
physhorizon doctor
```

Install the current public source checkout:

```sh
git clone https://github.com/SciMate-AI/PhysHorizon.git
cd PhysHorizon
python -m pip install -e .
physhorizon doctor
```

For development and local documentation:

```sh
python -m pip install -e '.[dev,docs]'
```

## Enable formal verification

```sh
physhorizon setup-lean
physhorizon doctor
```

Setup installs the locked toolchain, checks out exact dependency revisions,
obtains the Mathlib cache, and builds PhysHorizon. It requires Git and can need
substantial download space and time. It does not change the default Lean
toolchain or shell profile.

A checkout builds its own `lean/` directory. A wheel includes project Lean
sources and locks, then creates a writable project in a content-versioned user
cache. It does not write compiled files into site-packages or ship Mathlib,
textbook scans, or pretrusted certificates.

```sh
# Rebuild an already provisioned project without an intentional download.
physhorizon setup-lean --build-only

# Choose a writable verification project.
physhorizon setup-lean --project /absolute/path/to/verification
export PHYSHORIZON_LEAN_PROJECT=/absolute/path/to/verification
physhorizon doctor
```

`PHYSHORIZON_CACHE_DIR` changes the wheel cache. `PHYSHORIZON_LEAN_PROJECT`
selects a verification project for subsequent calls. Existing mismatched sources
or dependency revisions are rejected rather than overwritten.

## Understand readiness

`doctor` reports versions, paths, and readiness. It never downloads or builds.
Without a ready backend, proof dimensions remain `pending`. Run setup explicitly
and retry. Exit code zero means the command executed; read the assessment verdict
for mathematical success.

## Build these tutorials

```sh
python -m pip install -e '.[docs]'
mkdocs serve
mkdocs build --strict
```
