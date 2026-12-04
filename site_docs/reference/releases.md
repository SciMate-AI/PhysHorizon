# Release process

The public source repository is
[SciMate-AI/PhysHorizon](https://github.com/SciMate-AI/PhysHorizon).
The bilingual documentation is hosted at
[scimate-ai.github.io/PhysHorizon](https://scimate-ai.github.io/PhysHorizon/).
Install the published package with `python -m pip install physhorizon`.
Release metadata is available on [PyPI](https://pypi.org/project/physhorizon/).

## Validate locally

```sh
python -m pip install -e '.[dev,docs]'
python tools/check_release.py
python tools/smoke_wheel.py dist/physhorizon-0.24.0-py3-none-any.whl
mkdocs build --strict
PHYSHORIZON_REQUIRE_LEAN=1 python -m unittest discover -s tests -v
python tools/check_design.py
```

The wheel test installs into a fresh environment and runs from outside the
checkout. It checks packaged Lean sources, schemas, resource preparation,
backend-free behavior, and an actual proof when a configured backend is ready.
Neither the wheel nor source distribution includes textbook scans or local
build/dependency caches.

## Publish

1. Review the exact release artifact and version. Confirm repository rights,
   license, package-name availability, and a passing CI run.
2. Push the reviewed sources to the public SciMate-AI/PhysHorizon repository.
   Keep GitHub Pages configured to use GitHub Actions for hosted documentation.
3. Configure a PyPI Trusted Publisher for the repository, workflow
   `release.yml`, and GitHub environment `pypi`. Configure TestPyPI separately
   using environment `testpypi` if desired. These are account settings, not
   repository secrets.
4. Create the matching version tag (for example, v0.24.0) on the reviewed commit.
   Run the manual release workflow from that tag. Publishing targets run the
   required-backend suite, module rechecks, and actual wheel verification. Its default is
   artifact validation only. Select TestPyPI or PyPI explicitly for upload.
5. Confirm the public package installation and website. Remove the pre-release
   availability note only after those checks succeed.

The repository provides the workflow; it does not create a publisher identity,
claim a package name, or infer authorization from a configuration file. Package
uploads and external publication are explicit maintainer actions.

## Source artifacts

Wheels include Python code, JSON schemas, original Lean sources, and lock files.
Lean/Mathlib dependencies are provisioned separately. Source distributions use
an explicit allowlist and exclusions. Keep third-party licenses with the code
that requires them. Update `CITATION.cff` after an actual release; do not invent
a paper identifier or DOI.

## Local publication with an existing token

An authorized maintainer can publish the same checked wheel and source
distribution with Twine. Use an existing OS-keyring credential for
`https://upload.pypi.org/legacy/`, username `__token__`, or supply the credential
through a local secret mechanism. Never put a token in source, logs, command
arguments, or a release archive.

```sh
python tools/check_release.py
python tools/smoke_wheel.py dist/physhorizon-0.24.0-py3-none-any.whl --require-lean
python -m twine upload --non-interactive --username __token__ \
  --repository-url https://upload.pypi.org/legacy/ \
  dist/physhorizon-0.24.0-py3-none-any.whl dist/physhorizon-0.24.0.tar.gz
```

The first accepted upload creates a new PyPI project; no separate project
creation request is needed. Confirm remote file hashes, then install from the
public index in a clean environment. A source tag should identify the exact
release commit. Trusted Publishing is an alternative once configured; the
existence of a workflow alone does not configure PyPI account permissions.
