# Release process

The public source repository is
[SciMate-AI/PhysHorizon](https://github.com/SciMate-AI/PhysHorizon).
The English documentation is hosted at
[scimate-ai.github.io/PhysHorizon](https://scimate-ai.github.io/PhysHorizon/).
The intended package command, `python -m pip install physhorizon`, becomes
available after maintainers publish the first PyPI release.

## Validate locally

```sh
python -m pip install -e '.[dev,docs]'
python tools/check_release.py
python tools/smoke_wheel.py dist/physhorizon-0.19.0-py3-none-any.whl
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
4. Create the matching version tag (for example, v0.19.0) on the reviewed commit.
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
