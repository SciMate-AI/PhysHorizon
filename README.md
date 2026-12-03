# PhysHorizon

**Physical models with explicit scope. Derivations with checkable evidence.**

PhysHorizon is an open-source framework for formal physical modeling, physical
laws, model relationships, and verified calculations. It connects a structured
scenario to a chosen **Horizon**: its state space, laws, assumptions, domain, and
requested observations. Lean checks supported mathematical claims; explicit
contracts carry approximation and computational error across model boundaries.

The project is developed for the **scimate-ai** community. Contributions can be
small: one definition, one theorem, one model link, one solver adapter, or one
clear tutorial. A complete textbook is never a prerequisite.

> **Release status:** the source is available at
> [SciMate-AI/PhysHorizon](https://github.com/SciMate-AI/PhysHorizon).
> Version 0.19.0 is being prepared for its first PyPI release. The package-index
> installation command below becomes available after that release is published.

Read the [English tutorials and documentation](https://scimate-ai.github.io/PhysHorizon/).

## Install

After the first PyPI release:

```sh
python -m pip install physhorizon
physhorizon doctor
```

Install the current source release:

```sh
git clone https://github.com/SciMate-AI/PhysHorizon.git
cd PhysHorizon
python -m pip install -e .
physhorizon doctor
```

Python 3.9 or newer is required. The Python core has no third-party runtime
dependencies. Formal verification additionally needs the pinned Lean/Mathlib
project. Install it explicitly:

```sh
physhorizon setup-lean
physhorizon doctor
```

Setup downloads and builds the locked toolchain and dependencies. Evaluation
never installs software automatically. Without a ready backend, proof-dependent
results remain pending while independent checks retain their results. See the
[installation guide](site_docs/getting-started/installation.md) for source,
wheel, platform, cache, and troubleshooting instructions.

## Your first checked theorem

No physical parameter values or tolerance are needed to check a universal
statement. This example checks that two absolute-error bounds compose by the
triangle inequality.

```python
from physhorizon import evaluate, installed_index, replay

index = installed_index()
bundle = index.prepare("core.certified_theorems/scalar_triangle", {})
assessment = evaluate(bundle)
print(assessment["overall"])
print(replay(bundle, assessment)["verdict"])
```

With the backend ready, assessment and replay pass. A process exit code or
resource search hit alone is not a mathematical certificate.

```sh
physhorizon resources "quadratic closure" --kind theorem
physhorizon describe mechanics.newton_particle/inertial_motion
```

Continue with [your first theorem](site_docs/tutorials/first-theorem.md),
[models and Horizons](site_docs/tutorials/model-and-horizon.md), and
[missing premises](site_docs/tutorials/reuse.md).

## What is implemented

- Immutable, content-bound scenarios, model contexts, claims, and evidence DAGs.
- Exact rational inputs and explicit units; unknown values stay unknown.
- Multi-step Horizon links with checked domains, observations, and error contracts.
- Actual Lean type, kernel, and transitive-axiom checks for supported statements.
- 406 universal theorem templates, including 370 mechanics templates.
- Newtonian particles, frames, rigid bodies, analytical mechanics, finite-particle
  moment projection, and several exact model builders.
- Supported Poisson candidates, meshes, residual estimates, and stored ReLU
  candidates with continuous error guarantees.
- Explicit resource discovery and premise matching for programmatic reuse.

These are bounded capabilities. General relativity, all of physics, arbitrary
natural-language problem solving, and universal solver certification are not
implemented. PhysHorizon does not include an agent or autonomous planning loop.

## Build with the community

Start with [CONTRIBUTING.md](CONTRIBUTING.md), the
[contribution map](site_docs/contributing/contribution-map.md), and the
[external extension example](examples/community_package/README.md).
Contribute a reviewable semantic component rather than waiting for an entire
textbook or discipline to be formalized.

The project separates discoverability from proof, source facts from model
assumptions, and a candidate result from a certified conclusion. Textbook
citations are optional; input provenance and exact proof-artifact binding are not.

## Develop and test

```sh
python -m pip install -e '.[dev,docs]'
python -m unittest discover -s tests -v
python tools/check_design.py
python tools/check_release.py
mkdocs serve
```

For the actual-backend suite:

```sh
physhorizon setup-lean
PHYSHORIZON_REQUIRE_LEAN=1 python -m unittest discover -s tests -v
python tools/check_lean.py
```

The [English documentation](site_docs/index.md) and
[public architecture guide](site_docs/reference/architecture.md) describe current
interfaces. Historical specifications remain in [spec.md](spec.md) and
[architecture.md](architecture.md); progress entries are historical records.

## License and citation

Original contributions use [Apache-2.0](LICENSE). Dependencies retain their own
licenses. Textbook scans and caches are excluded from release artifacts. See
[NOTICE](NOTICE), [GOVERNANCE.md](GOVERNANCE.md), and [CITATION.cff](CITATION.cff).
No paper or DOI is claimed before publication.
