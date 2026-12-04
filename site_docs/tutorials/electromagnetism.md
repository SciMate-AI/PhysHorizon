# Electromagnetic fields and Horizon links

Use **PhysHorizon 0.24.0 or later** and its built pinned Lean project.
See [installation](../getting-started/installation.md) for PyPI and source setup.

## Reusable fields and laws

`Scalar` is a C-infinity real field on a fixed Cartesian chart with one time and
three spatial coordinates. `Vector` combines three fields. `Field` holds E and B,
`Source` holds charge and current, and `Excitation` holds D and H. `Medium` selects
positive constant epsilon and mu, giving D=epsilon E and H=B/mu. Other constitutive
responses can use `Excitation` and `MaxwellOn` directly.

Maxwell equations are law predicates. They do not assume a candidate solution.
The existing `Model` separates scenario, assumptions, Horizon, laws and observation;
`lorentzParticle` reuses the mechanics particle builder. Genuine derivatives prove
charge continuity on open domains, local Poynting energy balance, potential field
identities and gauge invariance. A nonzero plane wave is an actual solution under
the checked relation epsilon*mu*c^2=1.

## Two different Horizon links

`steadyToStatic` and `staticToSteady` preserve the scene, state and observation
under explicit stationarity, proving equivalence of law descriptions.
`inductionApproximation` compares electric-field observations retaining or dropping
-partial_t A in a **fixed potential representation**. Its component error is
bounded by |partial_t A_i| and uses the existing generic approximation composition.
The split is gauge-dependent; the full E and B are gauge-invariant. The approximate
field is not automatically a solution of the complete static Maxwell system.

For A_x=t/7 and phi=0, the electric field is -1/7; dropping induction gives zero.
The exact component error is 1/7 V/m. A charge of 3 C gives an electric-force error
of 3/7 N. These are derived input-specific results, not default tolerances. This
compares electric force; a changed magnetic force requires its own bound.

## Run the checks

The code exports the actual charge-conservation theorem type, verifies three
universal link theorems, then checks the concrete induction and force errors.
Runnable source: [electromagnetism.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/electromagnetism.py).

```python
from physhorizon import evaluate, replay, installed_index
from physhorizon.canonical import digest
from physhorizon.discovery import describe_theorems
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.theory_catalog import build_catalog

index = installed_index()
key = "electromagnetism.maxwell/charge_conservation"
description = describe_theorems(index, [key])
bundle = build_catalog("electromagnetism.horizon_links", [
    "static_equivalence", "induction_approximation", "induction_bound",
])
assessment = evaluate(bundle)
replayed = replay(bundle, assessment)
print(description["reason"], assessment["guarantee"], replayed["verdict"])

statement = """let P := PhysHorizon.ElectromagneticExamples.rampPotential (1/7)
  |(P.field.electric 0).value (0,0)-
    ((PhysHorizon.Electromagnetism.electrostaticField P.scalar).electric 0).value (0,0)|=1/7 ∧
  |(3:ℝ)*(P.field.electric 0).value (0,0)-
    3*((PhysHorizon.Electromagnetism.electrostaticField P.scalar).electric 0).value (0,0)|=3/7"""
proof = """by
  dsimp [Expected]
  constructor
  · simpa using (PhysHorizon.ElectromagneticExamples.ramp_induction (1/7) (0,0)).2.2
  · rw [PhysHorizon.Electromagnetism.electric_force_error]
    norm_num [PhysHorizon.ElectromagneticExamples.rampPotential,
      PhysHorizon.Electromagnetism.dt, PhysHorizon.Electromagnetism.partial_scale,
      PhysHorizon.ElectromagneticExamples.directional_clock]"""
binding = digest({"statement": statement, "proof": proof})
source = audit(HEADER, statement, proof, binding)
concrete = LeanBackend().check_source(source, binding)
concrete_replay = LeanBackend().check_source(source, binding)
print(concrete.to_dict())
print(concrete_replay.verdict)
```

With Lean ready, both requests and fresh replays pass. No acceptance threshold is
supplied. With no backend, independent checks retain their results and proofs stay
pending. `check_source` is a local developer API; JSON bundles cannot execute Lean.

## Extend the foundations

Stationary interface jump laws take explicit one-sided traces, a unit normal,
surface charge and surface current. A charged-plane example checks signs and
material factors. Trace existence and distributional derivations remain separate
extensions. General boundary PDE solvers, radiation reaction and relativistic
covariance are outside this first package. No agent runtime is added.
