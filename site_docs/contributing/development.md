# Development and review

## Local commands

```sh
python -m pip install -e '.[dev,docs]'
python -m unittest discover -s tests -v
python tools/check_release.py
mkdocs build --strict
python tools/check_tutorials.py
```

Formal changes require actual verification:

```sh
physhorizon setup-lean
PHYSHORIZON_REQUIRE_LEAN=1 python -m unittest discover -s tests -v
python tools/check_lean.py
```

A missing Lean installation may skip actual-backend tests in the ordinary suite.
The required-backend suite must fail rather than silently skip them.

## Bound experiment reports

`python tools/check_design.py` checks rebuildable examples and archived experiment
bindings. Runtime or formal-source changes invalidate old reports. Rebuild the
examples, actually rerun the affected experiment scripts under `tools/experiment_*.py`,
and refresh the contest example using its runner. Do not manufacture new hashes
for old claimed proofs. Do not rewrite unrelated historical progress entries.

## Public documentation

The bilingual website lives in `site_docs/`. English pages use `name.md` and
Simplified Chinese pages use `name.zh.md`. Keep headings, scope and code examples
in sync. The language menu opens the corresponding page; existing English URLs
stay unchanged and Chinese pages live under `/zh/`.

Use short runnable tutorials and state unsupported cases. `mkdocs build --strict`
checks navigation and links; `python tools/check_translations.py` checks page
coverage, shared code, repository labels and generated language links. The root
engineering specifications retain historical development detail; public API
changes must update the specification and both public language versions.

## Contribution review

A pull request should identify the physical question, formal statement, selected
Horizon, changed API, actual validation, and limitations. Broad abstractions
need a concrete use case. A test substitute, descriptor, hash, simulation exit
code, or capability claim must not be described as formal proof.
