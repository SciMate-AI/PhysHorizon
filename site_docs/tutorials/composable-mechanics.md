# Compose bodies, constraints, and observers

Use **PhysHorizon 0.24.0 or later** and its built pinned Lean project.
See [installation](../getting-started/installation.md) for PyPI and source setup.

**Keep core definitions small; grow models and theorems through composition.**
A force law, a constraint and an observer are separate modeling choices. They
can share one model interface and existing proofs. Their proposed solution is
created only when you request a check.

## A moving constraint seen from rotating coordinates

Take a 2 kg particle with initial position (1,1,1) m and velocity (2,2,2) m/s,
under force (4,4,4) N. Impose the ideal constraint

\[
x+y=2+4t,\qquad v_x+v_y=4.
\]

View the motion from coordinates rotating about the z axis at 2 rad/s:

```python
from physhorizon import MechanicalScene, newtonian, AffineConstraint, Observer, evaluate, replay

scene = MechanicalScene.create("A body under an explicit force and an ideal moving constraint.")
particle = newtonian().particle(
    scene, "body", mass="2", position=["1", "1", "1"], velocity=["2", "2", "2"],
    law={"kind": "constant", "force": ["4", "4", "4"]},
)
constraint = AffineConstraint.create([["1", "1", "0"]], ["4"], position=["2"])
observer = Observer.axial(
    origin=["0", "0", "0"], velocity=["0", "0", "0"],
    acceleration=["0", "0", "0"], angular_rate="2",
)
model = particle.constrained(constraint).observed_by(observer)
assert model.digest == particle.observed_by(observer).constrained(constraint).digest
assert not any(a.kind == "candidate_solution" for a in model.artifacts)
bundle = model.request(duration="3")
assessment = evaluate(bundle)
replayed = replay(bundle, assessment)
print(assessment["mechanical_model"]["views"])
print(assessment["overall"])
print(replayed)
```

The runnable source is `examples/tutorials/composable_mechanics.py`.
With Lean ready, both the assessment and replay return `pass`. Without a
backend, structural checks retain their result while proof checks remain pending.

The base-frame answer is

\[
x=1+2t,\quad y=1+2t,\quad z=1+2t+t^2.
\]

The multiplier is −4 N, so the reaction is (−4,−4,0) N and acceleration is
(0,0,2) m/s². These are proposed in the candidate artifact and then proved from
the independent force, constraint and initial data. The rotating-coordinate
acceleration at time zero is (4,−12,2) m/s². Using (0,0,2) instead omits the
rotation terms and fails the actual proof.

## What is checked

| Check | Why it matters |
| --- | --- |
| Exact Gram inverse | Establishes independence of constraint rows and the multiplier calculation |
| Lawful state exists | Prevents an inconsistent constraint from yielding a vacuous conclusion |
| Every lawful trajectory agrees on [0,3] | Certifies the answer, beyond checking one example trajectory |
| Position condition is retained | Differentiating a constraint must not discard its integration constant |
| Newton–d’Alembert correspondence | Reuses the existing analytical mechanics representation |
| Reaction power and energy balance | Moving constraints can supply or remove energy |
| Frame transformation of force, constraint and reaction | Keeps the same physical dynamics in the new coordinates |
| Equal observable behaviors | Establishes the link for all lawful motions with a shared base observation |

The reaction power here is −16 W. Thus the particle's kinetic plus external
potential energy need not be conserved; the checked statement is the actual
energy balance. A stationary homogeneous constraint is a different special case.

`constrained()` and `observed_by()` commute because the constraint is explicitly
expressed in the selected **base** frame. The compiler transforms it into the
observer frame. Adding another observer or constraint requires an explicit new
specification; repeated calls do not silently overwrite a component.

## Rigid bodies use the same composition path

`profile.rigid_body(...)` specifies finite positive material masses, distinct
reference points about their center of mass, initial center and angular velocity,
external base-frame force, and body-frame torque. It stores no solution pose.
`rigid.observed_by(observer)` uses two actual refinements:

```text
Rigid Euler model -> center-of-mass particle model -> observer-coordinate model
```

The first link requires force closure. The second carries all inertial terms.
The composition preserves center position and velocity. The checked candidate
also ties its pose derivatives to its angular velocity, checks the actual inertia
and Euler equations, and proves the equivalent base angular-momentum balance.

The complete examples in `examples/composable_mechanics/` include off-diagonal
inertia and nonzero torque. A zero torque substituted into that example fails
verification. The results and ten rejected proposals are preserved in
[the experiment archive](https://github.com/SciMate-AI/PhysHorizon/blob/main/docs/experiments/composed_mechanics.md).

## Extension boundaries

General smooth constraints, arbitrary trajectory-dependent forces, holonomic
position restrictions and differentiable observers use the generic Lean
constructors in `MechanicalComposition.lean`. Python currently compiles constant
full-row-rank affine constraints with constant force, Cartesian or axial observers,
and steady axial rigid candidates. A different rigid motion can still be
formalized in Lean; the finite candidate family is not an arbitrary rigid ODE solver.

Rigid contact and rolling constraints act on pose and rotation. The Python
interface explicitly rejects applying its particle constraint to a rigid body.
Contributors should supply the corresponding pose-space law and proved links.

Find reusable link propositions under `mechanics.composition` using the normal
[discovery and theorem interface](reuse.md). Search results describe premises;
actual theorem application must discharge them.
