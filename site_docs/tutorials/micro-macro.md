# Worked example: particles and the center of mass

Can the same system be represented by its center of mass without changing a
prediction? In an affine acceleration field, the center acceleration closes
exactly. In a quadratic field, the answer contains a measurable correction.
This example checks that correction, rather than assuming it is small.

## State the question and the two Horizons

We explicitly specify a one-dimensional inertial model, positive fixed masses,
and the external acceleration field `a(x) = 1 + 2x + 3x²` in SI units. The field
coefficients have units `m/s²`, `s⁻²`, and `m⁻¹s⁻²`, respectively.

| Particle | Mass (kg) | Position (m) | Velocity (m/s) |
| --- | --- | --- | --- |
| A | 1 | −1 | 2 |
| B | 3 | 1 | −2 |

The microscopic Horizon retains both particles. The macroscopic Horizon
retains only the mass-weighted center position and velocity. Both refer to
the same entity, exact state, field, and domain. This input specifies one
state; it does not assert a whole future trajectory.

## Run a checked link

Install the package and explicitly set up Lean as described in
[installation](../getting-started/installation.md). The code below also lives
in [examples/tutorials/micro_macro.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/micro_macro.py).
It works with the installed package, without a repository-relative input file.

```python
from physhorizon import evaluate, replay
from physhorizon.acceptance import policy
from physhorizon.coarse_graining import build_projection
from physhorizon.migration import with_acceptance

bundle = build_projection(
    masses=["1", "3"],
    positions=["-1", "1"],
    velocities=["2", "-2"],
    field=["1", "2", "3"],
)
assessment = evaluate(bundle)
print(assessment["moment_projection"]["moments"])
print(assessment["guarantee"])
replayed = replay(bundle, assessment)
print(replayed["verdict"])

strict_bundle = with_acceptance(
    bundle,
    policy("context", {"acceleration": "m/s^2", "kinetic_energy": "J"},
           limits={"acceleration": "2", "kinetic_energy": "5"}),
)
strict_assessment = evaluate(strict_bundle)
print(strict_assessment["guarantee"])
print(strict_assessment["acceptance"])
```

With the actual backend ready, the expected results are:

| Quantity / decision | Result | Meaning |
| --- | --- | --- |
| `center_position` | `1/2` m | Mass-weighted position |
| `center_velocity` | `-1` m/s | Mass-weighted velocity |
| `position_variance` | `3/4` m² | Lost positional spread |
| `micro_acceleration` | `5` m/s² | Mean acceleration of particles |
| `macro_acceleration` | `11/4` m/s² | Field evaluated at the center |
| `closure` | `9/4` m/s² | Signed difference between the two predictions |
| `micro_energy` / `bulk_energy` / `internal_energy` | `8` / `2` / `6` J | Exact kinetic-energy decomposition |
| Original guarantee and replay | `pass` | Checked link; actual re-execution |
| Strict guarantee / acceptance | `pass` / `fail` | Correct theorem; caller's budgets are too small |

The last two numbers in `limits` are the caller's example requirements. The
system has no default physical tolerance. Without `limits`, it reports
guarantees and `acceptance` is `None`.

## Why these numbers follow

Define the mass-weighted mean and variance by

\[
M=\sum_i m_i,\qquad \langle f\rangle_m=\frac{1}{M}\sum_i m_i f_i,
\qquad \mathrm{Var}_m(x)=\langle (x-X)^2\rangle_m,\quad X=\langle x\rangle_m.
\]

For an arbitrary quadratic field \(a+bx+cx^2\), the Lean theorem proves

\[
\langle a+bx+cx^2\rangle_m-(a+bX+cX^2)=c\,\mathrm{Var}_m(x).
\]

Here \(X=1/2\), so the left side is \(5-11/4=9/4\); the right side is
\(3\cdot3/4=9/4\). Similarly,

\[
\sum_i\frac{m_i v_i^2}{2}=\frac{MV^2}{2}+\frac{M\mathrm{Var}_m(v)}{2}=2+6=8\ \mathrm J.
\]

The concrete checker verifies the printed rational values and these identities
in the same expected Lean proposition. Python arithmetic alone does not certify
the physical relation.

## Read the code by responsibility

`build_projection` creates a Scenario with unresolved source slots, then a
separate explicit model state, two Horizons, aligned views, a claim, and a
request. The supplied numbers belong to the selected model state. They are not
silently inserted as observed Scenario facts.

`evaluate` validates those meanings and dispatches to the registered checker.
`moments` contains exact computed values; `guarantee` says whether the required
evidence checks completed. `replay` actually evaluates the bound request again.
`with_acceptance` creates a new immutable request with a caller-owned policy;
it does not overwrite the original evidence or change the physical state.

## What about time evolution?

For a complete dynamic example in the 0.20.0 development library, see
[two actual motions and their error bound](dynamic-horizon.md).

This JSON dialect checks a specified state. The separate general theorems
`center_dynamics` and `center_flow_bound` concern actual motion, with individual
Newton laws, internal-force cancellation, and explicit all-time hypotheses.
A state identity cannot replace those premises. For a real counterexample,
two particles at \(x=\pm1\) can remain stationary in \(a(x)=x^2-1\), while
a point at their center would accelerate at \(-1\). The nonzero variance term
explains the discrepancy; a failed candidate proof alone would not establish it.

See the [formal source](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/CoarseGraining.lean),
the [experiment record](https://github.com/SciMate-AI/PhysHorizon/blob/main/docs/experiments/coarse_graining.md),
and [how to read the code](reading-the-code.md).
