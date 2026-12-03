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

## Start here

1. Follow [Installation](getting-started/installation.md).
2. Run the [Quickstart](getting-started/quickstart.md).
3. Check [your first theorem](tutorials/first-theorem.md).
4. Keep [scenarios and models separate](tutorials/model-and-horizon.md).
5. Contribute a [definition, theorem, link, or tutorial](contributing/contribution-map.md).

## A shared library, built in small pieces

Physics is too broad for one team. The contribution unit is a reviewable
semantic component, not an entire discipline or textbook. Extensions use
explicit registration, stable resource IDs, versioned contracts, and actual
checker results. Independent packages can use the Python and Lean interfaces.

The distribution contains 406 universal theorem templates, 19 built-in adapters
and checkers, and 45 Lean declaration modules. These counts do not mean every
mechanics topic or solver is supported. See the
[architecture](reference/architecture.md) and [trust model](reference/evidence.md).
