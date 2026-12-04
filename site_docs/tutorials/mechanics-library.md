# Use the mechanics theorem library

This example requires the **0.23.0 development checkout** with its pinned Lean
project built. The public PyPI package remains 0.19.0. Follow the
[source installation guide](../getting-started/installation.md).

The library combines shared motion, field, derivative, law and model objects.
A theorem is reusable through a Lean import or the deterministic resource API;
its prerequisites remain part of the proposition. You can supply your own
derivation without waiting for a textbook example to be added.

## A fluid calculation with actual walls

Consider steady flow between parallel plates at y=0 and y=H. The plates move
with velocities U₀ and U₁, the pressure gradient is G, and the dynamic viscosity
is μ. The chosen incompressible Newtonian model has

\[
v=(u(y),0),\qquad
u(y)=U_0+(U_1-U_0)y/H+G y(y-H)/(2\mu).
\]

The field is a proposed solution. `actual_navier_stokes` checks its actual
first and second derivatives against the Navier–Stokes equations;
`no_slip_walls` checks both plate velocities; `flux` proves the integral

\[
Q=H(U_0+U_1)/2-GH^3/(12\mu).
\]

For this input, take ρ=5, μ=2, H=3, U₀=1, U₁=4, G=−2 and p(0)=7 in a
consistent SI interpretation. The resulting flux per unit span is **39/4**.
These values are model parameters. The flux is derived from them; it is not a
tolerance or an answer assumed in the initial state.

## Run the checks

The complete runnable source is
[mechanics_library.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/mechanics_library.py).

```python
from physhorizon import evaluate, replay, installed_index
from physhorizon.canonical import digest
from physhorizon.discovery import describe_theorems
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.theory_catalog import build_catalog

index = installed_index()
key = "mechanics.viscous_channel/actual_navier_stokes"
description = describe_theorems(index, [key])
bundle = build_catalog("mechanics.viscous_channel", [
    "actual_navier_stokes", "no_slip_walls", "flux",
])
assessment = evaluate(bundle)
replayed = replay(bundle, assessment)
print(description["reason"], assessment["guarantee"], replayed["verdict"])

statement = """PhysHorizon.Continuum.NavierStokes
  (PhysHorizon.FluidTransport.constantField 5)
  (PhysHorizon.ViscousChannel.flow 2 3 1 4 (-2))
  (PhysHorizon.ViscousChannel.pressure 7 (-2)) 2 (fun _ => 0) Set.univ ∧
  PhysHorizon.ViscousChannel.profile 2 3 1 4 (-2) 0 = 1 ∧
  PhysHorizon.ViscousChannel.profile 2 3 1 4 (-2) 3 = 4 ∧
  (∫ y in (0 : ℝ)..3, PhysHorizon.ViscousChannel.profile 2 3 1 4 (-2) y) = 39/4"""
proof = """by
  refine ⟨PhysHorizon.ViscousChannel.actual_navier_stokes 5 2 3 1 4 (-2) 7
    (by norm_num), ?_, ?_, ?_⟩
  · norm_num [PhysHorizon.ViscousChannel.profile]
  · norm_num [PhysHorizon.ViscousChannel.profile]
  · rw [PhysHorizon.ViscousChannel.flux 2 3 1 4 (-2) (by norm_num)]
    norm_num"""
binding = digest({"statement": statement, "proof": proof})
source = audit(HEADER, statement, proof, binding)
concrete = LeanBackend().check_source(source, binding)
concrete_replay = LeanBackend().check_source(source, binding)
print(concrete.to_dict())
print(concrete_replay.verdict)
```

The first request checks three universal propositions and replays their
certificates. `describe_theorems` exports the actual full type, including μ≠0
and H≠0 where required. The second check instantiates the library with concrete
parameters and proves the equations, wall values and flux together. The
expected proposition and candidate proof are written separately. A fresh
backend then checks the same source again.

With Lean ready, both checks and replays pass; `assessment["acceptance"]` is
`None`. With no backend, structural checks still pass and proof checks stay
pending. `check_source` is a trusted local developer interface; bundles cannot
submit executable Lean source.

## Follow the dependencies

`ViscousChannel` constructs a `Continuum.SmoothVelocity`, including derivative
witnesses. Its field equation uses the existing `Continuum.NavierStokes` law.
`FluidTransport` derives conservative momentum and kinetic-energy transport
from those same fields. `CauchyTransport` allows a general stress and an
unspecified constitutive law, deriving total energy from mass, momentum and
internal-energy balance.

Other reusable chains in this development library include:

| Input and model | Reused structures | Checked conclusion |
| --- | --- | --- |
| Finite sequences of one-dimensional collisions | `Impacts` pair law and `CollisionHistory.Step` | Flight geometry, momentum and energy loss compose over the history |
| A rolling disk | `Motion`, `Nonholonomic.Constraint`, d'Alembert | Actual straight/circular motion, ideal reaction and zero reaction power |
| An HJ complete integral | `Principal`, parameter derivatives and mixed differential | Constants determine the velocity and lift to Hamilton motion |
| An open convex compatible strain field | Differentiable fields and closed-form potentials | A displacement exists with the specified symmetric gradient |
| A moving three-dimensional material body | `Deformation`, continuity and change of variables | Mass and Reynolds derivatives over the physical moving image |
| A nonlinear canonical change of representation | Canonical transport and an action-energy model | Constructed global motion, group law and observable transport |

Each row has its own explicit domain and hypotheses. For example, the rolling
disk's zero-yaw branch has a separate straight-motion construction; the formula
for curved rolling is not evaluated by dividing by a zero yaw rate.

## From an actual orbit to scattering

The new `mechanics.hyperbolic_scattering` catalog starts with the actual
Kepler trajectory and proves its incoming and outgoing velocity limits.
It defines the observed deflection from those vectors and derives
θ=2 arcsin(1/e). The half-angle relation is a result of the trajectory proof.
Angular momentum divided by the limiting speed supplies the impact parameter,
which connects to the existing cross-section Jacobian and Rutherford formula.

For a=2, e=5/4 and n=3, the proved velocity limits are (24/5,18/5,0)
and (−24/5,18/5,0). Their speed is 6, the impact parameter is 3/2,
the half-angle sine is 4/5, and μ/v∞²=2. This is attractive Kepler
scattering in its canonical plane; arbitrary Cartesian reconstruction remains
a separate obligation.

## Proving an analytic prerequisite

`mechanics.korn` uses actual Fréchet derivatives of Schwartz displacement
components on Rⁿ. Mixed derivative symmetry and two integrations by parts
prove 2∫|sym∇u|²=∫|∇u|²+∫|div u|². Nonnegativity then gives Korn's
inequality and, for μ>0 and λ≥0, a Lamé energy lower bound.

The same identity and inequality extend to the L² closure of actual smooth
gradients. `AdmissibleGradient` means membership in that closure; its
definition does not assume the estimate. An arbitrary L² matrix is not
automatically a displacement gradient. A bounded-domain weak displacement
problem still needs its own boundary traces, Poincaré estimate, Hilbert
realization and load assumptions.

The library does not yet contain a general nonlinear KAM existence proof,
general bounded-domain weak elasticity, or every theorem in the reference books. The
invariant-torus module checks the parameterization equation, finite Fourier
corrections, small divisors and residual bounds. A physical torus also requires
periodicity and embedding conditions. Those results retain their precise names and
types rather than being presented as the full KAM theorem.
