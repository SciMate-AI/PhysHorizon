# Architecture

PhysHorizon is a formalization library with explicit computation adapters. It
separates three questions: what a model says, whether its derivation is checked,
and whether a requested acceptance criterion is met.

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
| Assessment / replay | Independent results and actual deterministic re-execution |

The index does not prove applicability. The ledger does not certify evidence.
The numerical solver does not choose the theorem being checked.

## Extensibility

Independent packages can register descriptors, builders, adapters, and checkers.
New physics should introduce the right semantic structures rather than relabeling
an unrelated scalar language. Current tensor/manifold support is a bounded affine
subset; current solver certification is not a universal FEM/CFD/DFT interface.

The system contains no agent, automatic law-selection loop, or natural-language
facts-to-truth shortcut. Future callers can use ordinary deterministic interfaces.
