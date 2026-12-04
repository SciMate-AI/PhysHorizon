# Architecture

PhysHorizon is a formalization library with explicit computation adapters. It
separates three questions: what a model says, whether its derivation is checked,
and whether a requested acceptance criterion is met.

**Keep core definitions small; grow models and theorems through composition.**
Reuse is established by actual definition and proof dependencies. Add a new core
structure when the physical semantics require one; new examples can instantiate
or compose existing structures.

## Data flow

```text
Source information
  -> Scenario + explicit modeling context
  -> Horizon + physical model
  -> mathematical claims and computation specifications
  -> registered adapters and checkers
  -> bound evidence, guarantees, and optional acceptance decisions
```

The public Python runtime uses immutable artifacts and content-pinned references.
A Bundle is a dependency graph with an explicit evaluation request. Different
models of the same scenario can be linked without forcing them into a single
reduction tree.

## Main components

| Component | Responsibility |
| --- | --- |
| Artifact / Bundle | Exact contents, references, versions, dependency graph |
| Theory package | Definitions, laws, full theorem types, supported builders |
| Horizon link | Model interpretation, observable alignment, domain, error contract |
| Registry | Explicit adapter and checker registration |
| Lean backend | Expected-type, kernel, and transitive-axiom checks |
| Resource index | Discovery metadata and explicit request construction |
| Statement ledger | Declared source/assumption/unknown/candidate/result roles |
| Theory profile / mechanical model | Explicit conventions and shared law-based definitions, followed by separate candidate requests |
| Assessment / replay | Independent results and actual deterministic re-execution |

The index does not prove applicability. The ledger does not certify evidence.
The numerical solver does not choose the theorem being checked.

## Extensibility

Independent packages can register descriptors, builders, adapters, and checkers.
New physics should introduce the right semantic structures rather than relabeling
an unrelated scalar language. The JSON geometry dialect covers affine charts
and finite-dimensional tensors. The development Lean library additionally
uses actual manifold atlases and tangent spaces for local motion, and actual
differential forms for chart-level results. These are separate interfaces;
the JSON dialect does not thereby accept arbitrary manifolds. Current solver
certification is not a universal FEM/CFD/DFT interface.

The system contains no agent, automatic law-selection loop, or natural-language
facts-to-truth shortcut. Future callers can use ordinary deterministic interfaces.

## Shared theory cores

The 0.21.0 development library separates Cartesian kinematics from specific
force examples and connects particles and finite systems to the generic
`Model` semantics. Newton, Lagrange and Hamilton representation bridges preserve
the same context and observation. Center-of-mass links require an actual force
closure proof. Existing solution and conservation theorems remain reusable.

Versioned Newtonian profiles expand common conventions into explicit context.
They retain original Scenario facts and unknowns, and record defaults and
overrides. Model definitions can remain partial; requesting a concrete checked
solution creates a separate candidate. See [the worked tutorial](../tutorials/mechanical-models.md).

The 0.22 development extension connects constraints, observers and rigid bodies
to these same interfaces. Force/reaction transport establishes equivalent
observer descriptions; rigid-to-center and center-to-observer refinements
compose while preserving the declared observation. The finite Python compiler
and the general Lean constructors have different supported ranges, detailed in
the [composition tutorial](../tutorials/composable-mechanics.md).
