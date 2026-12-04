# Physical reasoning that can be checked

PhysHorizon makes physical scenarios, model choices, laws, derivations, and
approximation contracts explicit code objects. It checks what follows from a
chosen model and keeps conditions attached to the conclusion.

A **Horizon** specifies the entities, state space, scales, laws, domain, and
observations used by a model. Different Horizons describe the same system.
A verified link explains which observations agree, under what conditions, and
with what error.

!!! info "Install from PyPI"
    Run `python -m pip install physhorizon` to install
    [version 0.19.0](https://pypi.org/project/physhorizon/0.19.0/).
    Source is available at [SciMate-AI/PhysHorizon](https://github.com/SciMate-AI/PhysHorizon).

## See a concrete physical result

In a quadratic acceleration field, two particles have mean acceleration
`5 m/s²`, while the same field at their center gives `11/4 m/s²`. The checked
link identifies the exact correction `9/4 m/s²` as the field's quadratic
coefficient times the position variance. It also verifies `8 = 2 + 6 J` for
microscopic, bulk, and internal kinetic energy.

Run [the complete particle example](tutorials/micro-macro.md), including
proof/replay and an explicit budget that fails while the theorem passes.
Then compare [two gravity models](tutorials/free-fall.md) and read
[code design and meaning](tutorials/reading-the-code.md) to understand the
objects behind the calls.

## Start here

1. Follow [Installation](getting-started/installation.md).
2. Run the [Quickstart](getting-started/quickstart.md).
3. Check [your first theorem](tutorials/first-theorem.md).
4. Keep [scenarios and models separate](tutorials/model-and-horizon.md).
5. Contribute a [definition, theorem, link, or tutorial](contributing/contribution-map.md).

The [nine-page Chinese essay, “Why can't physics be formalized?”](assets/PhysHorizon-zh.pdf)
explores reality and models, Horizon links, a checked modeling counterexample,
and scientific judgment and open source in the AI era. A reusable
[development Skill](contributing/agent-development.md) helps external coding
assistants follow the same contribution and evidence workflow.

## A shared library, built in small pieces

Physics is too broad for one team. The contribution unit is a reviewable
semantic component, not an entire discipline or textbook. Extensions use
explicit registration, stable resource IDs, versioned contracts, and actual
checker results. Independent packages can use the Python and Lean interfaces.

The public 0.19.0 distribution contains 406 universal theorem templates,
19 built-in adapters and checkers, and 45 Lean declaration modules. The 0.23.0
development checkout contains 777 templates and 96 declaration modules,
including [dynamic Horizon links](tutorials/dynamic-horizon.md) and
[shared mechanics models and profiles](tutorials/mechanical-models.md), and
[composable bodies, constraints and observers](tutorials/composable-mechanics.md). The [mechanics library tutorial](tutorials/mechanics-library.md) checks a viscous flow with both walls and exact flux. These counts
do not mean every mechanics topic or solver is supported. See the
[architecture](reference/architecture.md) and [trust model](reference/evidence.md).
