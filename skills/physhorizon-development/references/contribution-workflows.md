# Contribution workflows

All paths below are relative to the target checkout, not the installed skill.
Read the current specification before using a signature from an old example.

## Add or reuse a theorem

Read `site_docs/tutorials/first-theorem.md`, `site_docs/tutorials/reuse.md`,
`src/physhorizon/discovery.py`, and the relevant declaration under
`lean/PhysHorizon/`. Installed catalogues are in `theory_catalog.py` and
`mechanics*_catalog.py` under `src/physhorizon/`.

Start with the full mathematical type and its necessary premises. If adding
a catalogue entry, connect the exact declaration, expected type, descriptor,
and supported request builder. Search metadata alone must never discharge a
premise. For external development, use `examples/community_package/` instead
of editing the built-in catalogue. A law-independent observation can quantify
over admissible candidate laws; existence prevents vacuous certification.

## Add a physical model or Horizon link

Read `site_docs/tutorials/micro-macro.md`, `src/physhorizon/coarse_graining.py`,
`lean/PhysHorizon/CoarseGraining.lean`, and `tests/test_coarse_graining.py`.
For an ordered chain, inspect `composition.py` and `tests/test_composition.py`.

Describe the same physical subject in both views. Specify the projection or
relation, observation alignment, domain, and units; derive the link theorem
and error contract. Distinguish a specified-state identity from a theorem
about actual trajectories. Time evolution requires its own existence,
equation, and all-time assumptions. Compose errors with the appropriate
stability factors and dependence assumptions, not by adding every number.

For a new JSON dialect, implement a strict validator, exact encoder, request
builder, checker, and explicit registration. Do not claim general manifold or
solver support by renaming an unrelated scalar dialect. Schema/dialect changes
need the corresponding version change described in `spec.md`.

## Connect an external solver or package

Use `examples/community_package/extension.py` and its runner to see independent
resource/builder/adapter/checker registration. Keep computation and certification
separate: a solver's successful exit does not establish that it solved the
requested equation, boundary conditions, discretization, or precision.

Keep externally generated candidates as candidates. A certificate must bind
the exact inputs, output, statement, checker implementation, and environment.
Do not add an untrusted source-execution service as part of an ordinary adapter.

## Validate a contribution

Run commands from the checkout root, using its configured Python environment:

```sh
python3 -m unittest discover -s tests -v
python3 tools/check_design.py
```

For actual runtime/formal verification after an explicit backend setup:

```sh
physhorizon doctor
PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v
python3 tools/check_lean.py
```

`physhorizon setup-lean` explicitly downloads/builds a pinned project when the
task calls for provisioning. Evaluation must not install tools implicitly.
Run the affected `tools/experiment_*.py` scripts when source changes invalidate
their archived reports. Follow the existing experiment runner to regenerate
records; never synthesize proof results by editing hashes. After changing free
fall sample semantics, run `python3 examples/free_fall/build_bundle.py`.

For public documentation:

```sh
mkdocs build --strict
python3 tools/check_translations.py
python3 tools/check_tutorials.py
```

Use `python3 tools/check_tutorials.py --require-lean` when claiming the examples
actually pass formal checks. English pages use `name.md`, Chinese pages use
`name.zh.md`; fenced code must match. Describe code by its meaning and show a
real input, expected observation, and interpretation of each result.
