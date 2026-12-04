# Python and CLI

## Core Python

```python
from physhorizon import Artifact, ArtifactRef, Bundle, evaluate, replay
from physhorizon import installed_index, ResourceDescriptor, ResourceIndex, StatementLedger
from physhorizon import newtonian, TheoryProfile, MechanicalScene, MechanicalModel
from physhorizon import Observer, AffineConstraint, RigidModel, ComposedModel
from physhorizon.discovery import describe_theorems, match_theorem, replay_application
from physhorizon.discovery import find_contract_paths
from physhorizon.plugins import Registry, HorizonLinkPlugin, TheoremChecker
```

Use explicit `registry=` arguments for independently registered extensions.
`ResourceIndex.prepare` builds a Bundle; it does not execute it. Builders must
be registered explicitly. A resource without one returns `resource_no_builder`.

In the development checkout, `model.constrained(constraint)` and
`model.observed_by(observer)` compose immutable definitions. Newtonian profiles
also expose `rigid_body(...)`. The existing `mechanics.core_models/adapter`
accepts these definitions through `prepare`; it creates a request, and the same
checker verifies supported candidates and actual refinement links. See the
[composition tutorial](../tutorials/composable-mechanics.md) for parameters,
meaning and supported families.

## Mechanics theorem catalogs (0.24.0)

The same `build_catalog(catalog_id, names=None)` and resource APIs now expose
22 additional catalogs for complete linear flows, collision histories, rolling,
HJ complete integrals, compatible strain and continuum/material transport.
No additional plugin or JSON executable-source field is needed. See the
[worked mechanics tutorial](../tutorials/mechanics-library.md) for a complete
Navier–Stokes, boundary and flux check. The finite mechanical-model candidate
compiler retains its documented supported families.

Two further catalogs, `mechanics.hyperbolic_scattering` and `mechanics.korn`,
add 26 full statements. They expose actual orbit asymptotes and observed
deflection, plus the Korn identity and Lamé gradient bound on smooth fields
and their L² gradient closure. Existing resource preparation, expected-type
checking and fresh replay apply unchanged. The full index has
805 theorem templates and 1280 resources.

## Electrodynamics foundations (0.24.0)

Five catalogs under `electromagnetism.*` expose 28 independently specified full
propositions. Use `build_catalog`, `installed_index().prepare`, `describe_theorems`
and the existing installed-theory checker. No new executable-source JSON field
is introduced. See [the runnable tutorial](../tutorials/electromagnetism.md).

Lean objects separate smooth fields, sources, constitutive response, potentials,
interface data and law predicates. Static model refinements preserve prior laws,
assumptions and observations. Induction observation bounds use the generic
approximation interface in a fixed potential representation; they do not assert
that a dropped-induction field satisfies all static Maxwell laws.

## CLI

| Command | Purpose |
| --- | --- |
| `doctor` | Report package and pinned backend readiness without downloading |
| `setup-lean [--build-only] [--project PATH]` | Explicitly provision/build verification |
| `resources QUERY [--kind KIND] [--tag TAG]` | Search installed metadata |
| `describe RESOURCE_ID...` | Export actual Lean theorem types |
| `prepare RESOURCE_ID ARGUMENTS_JSON_FILE --output FILE` | Build a request |
| `inspect BUNDLE` | Show references and dependency order |
| `check BUNDLE` | Validate structure and dialect |
| `run BUNDLE --output FILE` | Execute registered checks |
| `explain ASSESSMENT` | Read a result summary |
| `replay BUNDLE ASSESSMENT` | Re-execute and compare |
| `match-theorem RESOURCE_ID GOAL_FILE` | One explicit local theorem application |
| `ledger LEDGER_JSON STATEMENT_ID` | Audit declared information-role dependencies |

CLI execution success and domain success are independent. A successfully
executed request can return pending, inconclusive, or failed dimensions.

## Compatibility

The package is pre-1.0. JSON envelopes currently use schema 0.1, while dialects
have their own versions. Digest-pinned inputs and checker implementations
invalidate stale evidence. Replay requires the same runtime and verification
environment; cross-version equality is not promised.
