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

In the 0.22 development checkout, `model.constrained(constraint)` and
`model.observed_by(observer)` compose immutable definitions. Newtonian profiles
also expose `rigid_body(...)`. The existing `mechanics.core_models/adapter`
accepts these definitions through `prepare`; it creates a request, and the same
checker verifies supported candidates and actual refinement links. See the
[composition tutorial](../tutorials/composable-mechanics.md) for parameters,
meaning and supported families.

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
