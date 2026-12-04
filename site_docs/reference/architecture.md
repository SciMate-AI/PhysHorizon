# Architecture

PhysHorizon is a formalization library with explicit computation adapters. It
separates three questions: what a model says, whether its derivation is checked,
and whether a requested acceptance criterion is met.

**Keep core definitions small; grow models and theorems through composition.**
Reuse is established by actual definition and proof dependencies. Add a new core
structure when the physical semantics require one; new examples can instantiate
or compose existing structures.

## Core development scope

Core maintainers prioritize reusable modeling foundations and verified Horizon
links: theory-specific spacetime structures, objects and fields, states, laws,
model composition, observables, validity domains, and evidence/error composition.
Different theories may retain different state spaces and mathematical semantics.
Textbooks guide the choice of foundations and examples; exhaustive theorem or
template coverage is not a core completion criterion.

General nonlinear KAM, complete global rigid-body/conic reconstruction from
arbitrary initial data, and general bounded-domain weak elasticity are optional
domain extensions with no current implementation commitment. Existing proofs
remain reusable. A model can define admissible behavior without a closed-form
solution for every initial state. A request that claims existence, uniqueness,
global validity or a certified numerical error must still discharge the relevant
obligations; an abstract assumption is not a proof for a concrete domain.

Prioritize additions that supply reusable semantics, establish or compose a
Horizon link, improve verification reliability, or complete the minimum
dependencies of a representative end-to-end example. Specialized results can
grow through theory packages under the same verification standards.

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

The 0.23 extension uses these existing interfaces for global flows, rolling and
collision histories, complete HJ integrals and continuum transport. The new
modules import the existing law and derivative structures. For example,
`CollisionHistory` combines `Impacts` events, while `MaterialTransport` connects
the continuity law to mass in a moving physical domain. The
[mechanics library tutorial](../tutorials/mechanics-library.md) follows these
dependencies through a checked boundary-flow calculation. These theorem
extensions do not widen the finite Python candidate compiler into an arbitrary
ODE/PDE solver.

The analytic follow-up proves actual Kepler velocity limits and defines the
scattering observation from them. It derives the half-angle and physical impact
parameter before reusing the cross-section Jacobian. A separate Korn module
derives the energy identity from actual smooth derivatives and integration by
parts, then extends it to the L² closure of smooth gradients. Neither step
changes the candidate language or adds a numerical tolerance.

## Electrodynamics foundations

The 0.24.0 package adds smooth fields, sources, constitutive response,
Maxwell laws, potentials and gauge transformations, interface data and charged
particles on a fixed Cartesian chart. Genuine derivatives establish continuity
and Poynting balance. Static refinements preserve existing laws; controlled
induction observations and electric-force errors use generic approximation
composition in a fixed potential representation. Five catalogs expose 28 full
propositions through existing checking and replay. See the [runnable tutorial](../tutorials/electromagnetism.md).
