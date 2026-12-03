# Contributing to PhysHorizon

**English** | [简体中文](CONTRIBUTING.zh-CN.md)

Thank you for helping build a shared, checkable physics library. A useful
contribution can be one definition, theorem, model builder, Horizon link,
solver adapter, counterexample, or tutorial. Do not wait to formalize an entire
textbook. Public documentation supports English and Simplified Chinese. Keep
paired pages in sync; discussion and contributions are welcome in either language.
Use stable English identifiers in code and document the physical meaning clearly.

## Get a working development environment

```sh
python -m venv .venv
# Activate the environment, then:
python -m pip install -e '.[dev,docs]'
physhorizon doctor
physhorizon setup-lean
```

Read the [contribution map](site_docs/contributing/contribution-map.md) and
[development guide](site_docs/contributing/development.md). The
[community package](examples/community_package/README.md) is a complete external
extension, including real verification and replay, with no built-in catalogue edits.

For coding-assistant workflows, use the versioned
[development Skill](skills/physhorizon-development/SKILL.md) and its
[usage guide](site_docs/contributing/agent-development.md). Read the
[worked particle example](site_docs/tutorials/micro-macro.md) and
[code design guide](site_docs/tutorials/reading-the-code.md) before extending
the interfaces. The Skill is a contributor tool, not an agent inside the library.

## Make a small, complete contribution

1. State the objects, model scope, laws, and requested observations.
2. Keep given facts, observations, assumptions, unknowns, candidates, and derived
   results separate. Never fill an unknown with a convenient numerical value.
3. Provide exact definitions and complete quantified statements. Keep modeling
   premises in theorem types. Use exact strings or fractions for physical values.
4. Register resources and builders explicitly. A discovery descriptor or plugin
   capability is not a proof, and a candidate path is not a checked link.
5. Add a runnable example and meaningful rejection cases: missing hypotheses,
   incompatible units/domains, false outputs, or stale evidence, as applicable.
6. Run relevant tests and actual Lean checks, then update the interface
   specification and architecture progress. Document remaining limitations.

## Before a pull request

```sh
python -m unittest discover -s tests -v
python tools/check_design.py
python tools/check_release.py
mkdocs build --strict
```

For changes to formal semantics, also run the required-backend suite and
`python tools/check_lean.py`. See the development guide for refreshing bound
experiment reports when the runtime or formal source changes.

Submit a focused change, explain what it means physically and mathematically,
and report what was actually checked. Do not claim a proof from hashes, tests,
solver success, or an unverified assumption. Include existing work's license
when reusing it. Do not upload textbook scans or private data.

## Review and collaboration

The review process checks mathematical correctness, physical interpretation,
interface compatibility, evidence binding, and clarity. General new abstractions
should be motivated by a working example. Major breaking changes begin with a
small design proposal. Maintainers apply the same rules to their own contributions.

By contributing, you agree to license original contributions under Apache-2.0.
Attribution and contribution history are retained. See [GOVERNANCE.md](GOVERNANCE.md),
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [CITATION.cff](CITATION.cff).
