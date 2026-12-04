# PhysHorizon

**English** | [简体中文](https://github.com/SciMate-AI/PhysHorizon/blob/main/README.zh-CN.md)

**Physical models with explicit scope. Derivations with checkable evidence.**

PhysHorizon is an open-source framework for formal physical modeling, physical
laws, model relationships, and verified calculations. It connects a structured
scenario to a chosen **Horizon**: its state space, laws, assumptions, domain, and
requested observations. Lean checks supported mathematical claims; explicit
contracts carry approximation and computational error across model boundaries.

The project is developed for the **SciMate-AI** community. Contributions can be
small: one definition, one theorem, one model link, one solver adapter, or one
clear tutorial. A complete textbook is never a prerequisite.

> **Release:** [PhysHorizon 0.24.0](https://pypi.org/project/physhorizon/0.24.0/)
> is available on PyPI. Source code is available at
> [SciMate-AI/PhysHorizon](https://github.com/SciMate-AI/PhysHorizon).

Read the [English tutorials and documentation](https://scimate-ai.github.io/PhysHorizon/)
or the [简体中文 documentation](https://scimate-ai.github.io/PhysHorizon/zh/).

The package provides [composable bodies, constraints and observers](https://scimate-ai.github.io/PhysHorizon/tutorials/composable-mechanics/).
Its principle is to keep core definitions small and grow models and theorems through composition.
Version 0.24.0 adds reusable electromagnetic fields, Maxwell laws,
Lorentz coupling and verified static/induction Horizon links. See the
[electromagnetism tutorial](https://scimate-ai.github.io/PhysHorizon/tutorials/electromagnetism/).

## Install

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
[installation guide](https://scimate-ai.github.io/PhysHorizon/getting-started/installation/) for source,
wheel, platform, cache, and troubleshooting instructions.

## A concrete example: when a center-of-mass model loses information

Two particles with masses 1 and 3 kg sit at −1 and 1 m, with velocities 2 and
−2 m/s. Choose the explicit acceleration field `a(x) = 1 + 2x + 3x²` in SI units.
How much changes if we retain only the center of mass?

```python
from physhorizon import evaluate
from physhorizon.coarse_graining import build_projection

bundle = build_projection(
    masses=["1", "3"], positions=["-1", "1"],
    velocities=["2", "-2"], field=["1", "2", "3"],
)
assessment = evaluate(bundle)
print(assessment["moment_projection"]["moments"])
print(assessment["guarantee"])
```

| Prediction / check | Result with the actual Lean backend ready |
| --- | --- |
| Center position / velocity | `1/2` m / `-1` m/s |
| Particle-mean acceleration / field at the center | `5` / `11/4` m/s² |
| Exact correction `c × position_variance` | `9/4` m/s² |
| Microscopic kinetic energy = bulk + internal | `8 = 2 + 6` J |
| Checked link guarantee | `pass` |

The numbers are model inputs; the correction and energy split are derived and
checked in Lean. No tolerance is required. A caller's stricter budgets may fail
while the link theorem still passes. The
[full worked example](https://scimate-ai.github.io/PhysHorizon/tutorials/micro-macro/)
explains every step and includes replay and this budget contrast. Also see
[two gravity models](https://scimate-ai.github.io/PhysHorizon/tutorials/free-fall/)
and [code design and meaning](https://scimate-ai.github.io/PhysHorizon/tutorials/reading-the-code/).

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

Continue with [your first theorem](https://scimate-ai.github.io/PhysHorizon/tutorials/first-theorem/),
[models and Horizons](https://scimate-ai.github.io/PhysHorizon/tutorials/model-and-horizon/), and
[missing premises](https://scimate-ai.github.io/PhysHorizon/tutorials/reuse/).

## What is implemented

- Immutable, content-bound scenarios, model contexts, claims, and evidence DAGs.
- Exact rational inputs and explicit units; unknown values stay unknown.
- Multi-step Horizon links with checked domains, observations, and error contracts.
- Actual Lean type, kernel, and transitive-axiom checks for supported statements.
- Version 0.24.0: 805 universal theorem templates, including 741 mechanics
  templates and 28 electromagnetic propositions; 1280 discoverable resources.
- Newtonian particles, frames, rigid bodies, analytical mechanics, finite-particle
  moment projection, and several exact model builders.
- Supported Poisson candidates, meshes, residual estimates, and stored ReLU
  candidates with continuous error guarantees.
- Explicit resource discovery and premise matching for programmatic reuse.

The library includes actual Hamilton-flow proofs, nonlinear
middle-axis escape, orbital time solutions, elastic boundary problems, and
microscopic-to-macroscopic trajectory bounds and exact memory laws. Try the
[dynamic Horizon example](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/dynamic_horizon.py)
with version 0.24.0 and the built pinned Lean project.

The package also provides a [shared model interface](site_docs/tutorials/mechanical-models.md):
choose `newtonian(dimension=2)`, define a particle with mass, initial conditions
and a force law, then call `model.request(duration="3")` to create a separate
candidate. The worked spring example checks an exact irrational frequency,
existence, every lawful trajectory, energy, and Newton/Lagrange/Hamilton
representation equivalence. Partial definitions retain unknowns and need no
candidate. Constant-force and finite-particle models reuse the same core.

These are bounded capabilities. General relativity, all of physics, arbitrary
natural-language problem solving, and universal solver certification are not
implemented. PhysHorizon does not include an agent or autonomous planning loop.

## Build with the community

Start with [CONTRIBUTING.md](https://github.com/SciMate-AI/PhysHorizon/blob/main/CONTRIBUTING.md), the
[contribution map](https://scimate-ai.github.io/PhysHorizon/contributing/contribution-map/), and the
[external extension example](https://github.com/SciMate-AI/PhysHorizon/tree/main/examples/community_package).
Contribute a reviewable semantic component rather than waiting for an entire
textbook or discipline to be formalized.

The project separates discoverability from proof, source facts from model
assumptions, and a candidate result from a certified conclusion. Textbook
citations are optional; input provenance and exact proof-artifact binding are not.

Coding assistants can follow the versioned
[development Skill](https://github.com/SciMate-AI/PhysHorizon/tree/main/skills/physhorizon-development)
and its [usage guide](https://scimate-ai.github.io/PhysHorizon/contributing/agent-development/).
The [nine-page Chinese essay, “Why can't physics be formalized?”](https://scimate-ai.github.io/PhysHorizon/assets/PhysHorizon-zh.pdf)
develops the philosophy, observable-based Horizon links, a certified modeling
counterexample, and why AI makes openly checked scientific knowledge matter;
its [editable source and build instructions](https://github.com/SciMate-AI/PhysHorizon/tree/main/docs/brief/zh)
are included in the repository.

Version 0.23.0 development sources add global linear flows, finite collision
histories, rolling constraints, complete Hamilton–Jacobi integrals, compatible
strains and moving-body/continuum transport. The [mechanics library tutorial](site_docs/tutorials/mechanics-library.md)
checks a viscous flow, both wall conditions and its exact flux. These additions
reuse existing law and motion objects through the same theorem/replay interface.
The analytic follow-up derives observed scattering from actual Kepler velocity
limits and proves the Korn inequality from derivatives and integration, extending
it to the L² closure of smooth gradients.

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

The [English documentation](https://scimate-ai.github.io/PhysHorizon/) and
[public architecture guide](https://scimate-ai.github.io/PhysHorizon/reference/architecture/) describe current
interfaces. Historical specifications remain in [spec.md](https://github.com/SciMate-AI/PhysHorizon/blob/main/spec.md) and
[architecture.md](https://github.com/SciMate-AI/PhysHorizon/blob/main/architecture.md); progress entries are historical records.

## License and citation

Original contributions use [Apache-2.0](https://github.com/SciMate-AI/PhysHorizon/blob/main/LICENSE). Dependencies retain their own
licenses. Textbook scans and caches are excluded from release artifacts. See
[NOTICE](https://github.com/SciMate-AI/PhysHorizon/blob/main/NOTICE), [GOVERNANCE.md](https://github.com/SciMate-AI/PhysHorizon/blob/main/GOVERNANCE.md), and [CITATION.cff](https://github.com/SciMate-AI/PhysHorizon/blob/main/CITATION.cff).
No paper or DOI is claimed before publication.
