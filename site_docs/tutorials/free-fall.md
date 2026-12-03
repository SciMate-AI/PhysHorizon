# Worked example: two gravity models

How much does replacing an inverse-square field with uniform gravity change
a prediction? PhysHorizon formalizes both models and their relation, including
the existence of the compared trajectories and first surface crossings.

## Separate the scene from the chosen model

The source scene describes a body falling near Earth. Its original numerical
slots remain unknown. The example's separate modeling context specifies
vacuum, a spherical fixed source, a radial test particle released from rest,
and the following exact model parameters:

| Parameter | Value | Unit |
| --- | --- | --- |
| Release height \(H\) | `100` | m |
| Source radius \(R\) | `6371000` | m |
| Surface acceleration \(g_0\) | `9.80665` | m/s² |

These values are explicit model specifications, not inferred measurements.
The two Horizons retain altitude and velocity but choose different field laws:

\[
\ddot z_{\rm inv}=-g_0\frac{R^2}{(R+z_{\rm inv})^2},\qquad
\ddot z_{\rm uni}=-g_0,\qquad z(0)=H,\quad \dot z(0)=0.
\]

## Run the repository example

Clone the repository and install its package as described in
[installation](../getting-started/installation.md). Run this code from the
checkout root; the input is a versioned example file in that checkout.
The same code is in
[examples/tutorials/free_fall.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/free_fall.py).

```python
from physhorizon import Bundle, evaluate, replay

bundle = Bundle.load("examples/free_fall/guarantees.bundle.json")
assessment = evaluate(bundle)
print(assessment["enclosures"])
print(assessment["guarantee"])
print(assessment["acceptance"])
replayed = replay(bundle, assessment)
print(replayed["verdict"])
```

With the actual backend ready, `guarantee` and replay pass; `acceptance` is
`None` because this request asks for guarantees without prescribing a tolerance.
Each enclosure contains exact rational endpoints and a display unit. A displayed
decimal or interval midpoint is not used as an acceptance decision.

## What is actually proved?

Let \(T_0=\sqrt{2H/g_0}\), and
\(\Delta g=g_0[1-(R/(R+H))^2]\). The link supplies:

| Obligation | Guaranteed meaning |
| --- | --- |
| Common preimpact domain | The trajectories and first crossings exist; relevant states stay in the stated domain |
| Field comparison | \(0\le g_0-g(z)\le\Delta g\) on \(0\le z\le H\) |
| Position comparison | \(0\le z_{\rm inv}(T_0)-z_{\rm uni}(T_0)\le\Delta g H/g_0\) |
| Event comparison | \(0\le T_{\rm inv}-T_0\le T_0H/R\) for the first surface crossing |

The position comparison uses the same time \(T_0\) in both models. Comparing
their positions at their respective landing times would answer a different
question. The formal certificate includes actual existence; a conditional
inequality over a possibly empty set of solutions would not suffice.

## Where to inspect each responsibility

- The [bundle builder](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/free_fall/build_bundle.py)
  constructs separate Scenario, context, Horizon, view, claim, link, and request objects.
- [free_fall.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/src/physhorizon/free_fall.py)
  validates the supported physical semantics and computes conservative enclosures.
- [FreeFall.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/FreeFall.lean)
  and [Trajectory.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/Trajectory.lean)
  contain the field, solution, domain, position, and event theorems.
- [lean_backend.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/src/physhorizon/lean_backend.py)
  checks the exact expected proposition, kernel proof, and transitive axioms.

The plugin supports these explicitly declared radial models; it is not a
natural-language problem solver. See [code design and meaning](reading-the-code.md)
for how the objects prevent assumptions and answers from being mixed together.
