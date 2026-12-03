# Scenarios, models, and Horizons

A scenario stores supplied information. A model selects a representation and
laws. A Horizon records scope. A derived solution must not silently become an
input fact.

This builder creates a supported exact Newtonian constant-force example. Its
defaults belong to the example, not to an arbitrary real scene.

```python
from physhorizon.newton import build_newton
from physhorizon import evaluate

bundle = build_newton()
for artifact in bundle.artifacts:
    print(artifact.id, artifact.kind)
assessment = evaluate(bundle)
print(assessment["overall"])
```

Use exact strings such as `"1/3"` for physical values. `Unknown` is not zero.
A symbolic theorem can quantify over an unknown numerical parameter without
assigning a value.

## Information roles

| Role | Meaning |
| --- | --- |
| `given` | Sourced input fact |
| `observed` | Sourced observation or boundary datum |
| `model_assumption` | Explicit modeling premise |
| `unknown` | Unresolved input or law |
| `candidate` | Proposed state, expression, or model |
| `derived` | Conclusion with evidence handles |

`StatementLedger` checks declared dependency edges. It does not interpret text
or certify evidence handles. A solved result cannot be reintroduced as an input
premise through a declared dependency.

## Ask for the observation you need

A complete state need not be unique for an observation to be determined.
`CertifiedObservation` requires a nonempty admissible behavior set and the
observation property for every allowed behavior. `Identifies` requires all
observations to equal the same answer. Candidate laws can remain quantified:
a common guarantee must hold across all allowed laws.

This excludes vacuous certification over an empty solution set. See
[evidence and trust](../reference/evidence.md).
