# A verified Horizon link between actual motions

This example connects two microscopic oscillators to a macroscopic oscillator.
It proves a bound for every time in an interval, rather than projecting just
one specified state. The microscopic and macroscopic views share the same
initial center position and velocity.

This tutorial needs the **0.20.0 development checkout** and its built pinned
Lean project. PyPI 0.19.0 does not contain these new catalogs. Follow the
[source installation](../getting-started/installation.md) instructions in the
checkout; evaluation does not install or build a backend implicitly.

## Specify the two models

In one inertial spatial dimension, retain two equal unit masses with Hooke
frequencies w+d and w−d. Each starts at A with zero velocity. The formal
library constructs both actual trajectories, including derivative witnesses:

\[
x_\pm(t)=A\cos((w\pm d)t).
\]

The microscopic view retains both particles. Projecting with the existing
mass-distribution object gives the center X and internal separation Y:

\[
X=A\cos(wt)\cos(dt),\qquad Y=-A\sin(wt)\sin(dt).
\]

The macroscopic view retains the oscillator \(x_0=A\cos(wt)\).
These are model definitions; neither the future trajectory nor the answer is
inserted into the original Scenario as a measured fact. The candidate motions
are differentiated and checked against the laws.

## Check the general result and reuse it

The runnable source is
[examples/tutorials/dynamic_horizon.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/dynamic_horizon.py).

```python
from physhorizon import evaluate, replay
from physhorizon.canonical import digest
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.theory_catalog import build_catalog

bundle = build_catalog("mechanics.moment_dynamics", [
    "microscopic_laws", "initial_alignment", "extended_closure", "hidden_dynamics",
    "variance_uniform", "position_error", "horizon_interval", "velocity_error",
    "exact_limit",
])
assessment = evaluate(bundle)
print(assessment["guarantee"])
replayed = replay(bundle, assessment)
print(replayed["verdict"])

statement = """∀ t ∈ Set.Icc (0 : ℝ) 4,
  |(PhysHorizon.MomentDynamics.center 3 2 (1/10)).position t 0 -
    (PhysHorizon.MomentDynamics.macroMotion 3 2).position t 0| ≤ 6/25"""
proof = """by
  intro t ht
  convert PhysHorizon.MomentDynamics.horizon_interval 3 2 (1/10) 4
    (by norm_num) t ht using 1 <;> norm_num"""
binding = digest({"statement": statement, "proof": proof})
source = audit(HEADER, statement, proof, binding)
concrete = LeanBackend().check_source(source, binding)
print(concrete.verdict)
concrete_replay = LeanBackend().check_source(source, binding)
print(concrete_replay.verdict)

memory_bundle = build_catalog("mechanics.memory_link", [
    "particle_projection_memory", "memory_bound", "cubic_closure",
    "equal_variance_different_skewness",
])
memory_assessment = evaluate(memory_bundle)
print(memory_assessment["guarantee"])
memory_replayed = replay(memory_bundle, memory_assessment)
print(memory_replayed["verdict"])
```

With the actual backend ready, both guarantees and every printed verdict
are `pass`. The first catalog request checks nine complete quantified propositions;
the memory request checks four more.
The local developer proof explicitly reuses the interval theorem at A=3, w=2,
d=1/10 and T=4; `norm_num` proves T≥0 and reduces the bound to 6/25.
No applicability or arithmetic step is inferred from search metadata.

The bound in the statement is \(3(1/10)^2 4^2/2=6/25\). This number is the
**derived error bound for this input**, not a physical tolerance. The caller
can later compare it with an independently chosen requirement. There is no
acceptance threshold in this request; `assessment["acceptance"]` is `None`.

## What is actually proved?

For arbitrary real A,w,d and T≥0, the theorem proves

\[
|X(t)-x_0(t)|\le\tfrac12|A|d^2T^2\quad(0\le t\le T).
\]

The library also proves a velocity error bound and the actual variance
identity \(\mathrm{Var}(x)=Y^2\le A^2\). That variance bound is derived
from the microscopic trajectories, not supplied as an unchecked hypothesis.
For d=0 the position link is exact at every time.

Retaining the hidden variable instead gives the exact closed equations

\[
\ddot X=-(w^2+d^2)X-2wdY,\qquad
\ddot Y=-(w^2+d^2)Y-2wdX.
\]

This makes a modeling choice testable: discard Y and use the proved error
contract, or retain Y and use the exact extended model. The frequency split
is an explicit parameter of the microscopic law. Changing it is a change of
model, not a counterexample with two states under one fixed law.

## Eliminate the hidden variable without losing its effect

The final request checks `mechanics.memory_link`. Write
\(\Omega=\sqrt{w^2+d^2}>0\) and \(c=2wd\). Solving the actual hidden
equation by the fundamental theorem of calculus gives

\[
Y(t)=Y_{\mathrm{free}}(t)-c\int_0^t
\frac{\sin(\Omega(t-s))}{\Omega}X(s)\,ds,
\]

where \(Y_{\mathrm{free}}=Y(0)\cos(\Omega t)+\dot Y(0)\sin(\Omega t)/\Omega\).
Substitution into the retained equation proves the exact memory law

\[
\ddot X=-\Omega^2X-cY_{\mathrm{free}}
+c^2\int_0^t\frac{\sin(\Omega(t-s))}{\Omega}X(s)\,ds.
\]

The theorem derives the history term from both microscopic equations; the
macro view does not simply assume it. If \(|X(s)|\le B\) on \([0,T]\),
`memory_bound` bounds the absolute integral by \(BT/|\Omega|\). The enclosure
is an explicit premise, and the bound is not an acceptance threshold.

`cubic_closure` also checks that a cubic force needs the third central moment.
Three equal masses at \((1,1,-2)\) and \((-1,-1,2)\) have the same mean zero
and variance two, while their mean cubes are \(-2\) and \(2\).
`equal_variance_different_skewness` proves this obstruction. Thus a reusable
link can expose exactly which discarded information a closure needs.

## Evidence and scope

`build_catalog` selects installed statements and proof entrypoints. `evaluate`
checks each full expected type, Lean kernel proof and transitive axioms;
`replay` re-executes the same content-bound request. The concrete statement
is written separately from the candidate proof. `audit` binds both to a digest,
and `check_source` checks the full expected type, kernel proof and axioms.
A fresh backend actually rechecks it. This is a trusted local developer API;
its source is not accepted from bundle JSON. Without a ready backend, proof
checks remain pending. The separate one-step premise matcher leaves arithmetic
conditions such as T≥0 as explicit obligations; this example proves them in Lean.

The actual source is
[MomentDynamics.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/MomentDynamics.lean)
and [MemoryLink.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/MemoryLink.lean).
This is a specific dynamic link with general parameters. It uses the existing
universal-theorem interface; the specified-state JSON projection dialect has
not become a solver for arbitrary microscopic dynamics.
