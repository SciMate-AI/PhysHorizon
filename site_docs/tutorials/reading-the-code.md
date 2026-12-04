# Code design and meaning

Read this after running the [particle example](micro-macro.md). The purpose is
to connect physical meaning to actual objects and calls, so that a successful
run is understandable and a contribution is reviewable.

## A Bundle is a question with dependencies

`Artifact` is an immutable semantic object. Its kind and dialect identify what
the payload means. Its input references pin dependencies by content. `Bundle`
collects these objects and selects one `evaluation_request`; it is not a bag
of formulas that the system interprets by guessing.

In the particle builder, the important objects are:

| Object ID | Role | What it does not assume |
| --- | --- | --- |
| `scenario` | Original system and unresolved source slots | Supplied model numbers are not promoted to observations |
| `context` | Frame, SI units, positive fixed masses, quadratic field choice | Those choices do not become universal physical facts |
| `state`, `field` | Explicit model state and acceleration coefficients | No future solution is supplied |
| `micro_horizon`, `macro_horizon` | Retained degrees of freedom and shared domain | A coarse representation need not be invertible |
| `micro`, `macro` | Two views of the same entity/state/field | Matching names alone do not establish alignment |
| `claim` | Exact projection proposition to be checked | The candidate result is not proof |
| `link` | Alignment and the claim supporting it | It cannot import another state's certificate |
| `acceptance`, `request` | Requested evidence and optional caller budgets | No system-wide physical tolerance is invented |

The concrete construction is in
[coarse_graining.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/src/physhorizon/coarse_graining.py).
Its `build_projection` function creates these objects; `FiniteMomentLink.validate`
checks entity, state, field, units, domain, package, and pinned references.

## Follow one call through the implementation

1. `evaluate(bundle)` calls structural and dialect validation. Unsupported
   semantics return a distinct execution state.
2. The explicit request selects a registered adapter. The adapter generates
   the required claims from the requested observation.
3. Exact arithmetic computes candidate values and conservative bounds.
   In this example, `projection_source` states those values in a full Lean
   proposition alongside the closure and energy identities.
4. The Lean backend checks the expected type, kernel proof, and transitive
   axioms. A proof of a different type or one depending on `sorry` is rejected.
5. Error contracts bind source/target views, context, domain, observation,
   unit, bound, claims, and certificates. Acceptance is evaluated separately.

The dispatch implementation is in
[engine.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/src/physhorizon/engine.py);
the formal identities are in
[CoarseGraining.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/CoarseGraining.lean).

## Physical laws are typed propositions too

Here are the actual definitions from
[Kinematics.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/Kinematics.lean)
and [Newton.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/Newton.lean),
inside the declared Newtonian Cartesian setting:

```lean
structure Motion (n : ℕ) where
  position : ℝ → Vec n
  velocity : ℝ → Vec n
  acceleration : ℝ → Vec n
  position_derivative : ∀ t i, HasDerivAt (fun s => position s i) (velocity t i) t
  velocity_derivative : ∀ t i, HasDerivAt (fun s => velocity s i) (acceleration t i) t

def SecondLaw {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n) : Prop :=
  ∀ t i, m*q.acceleration t i = force t i
```

`Motion` contains time-dependent functions and witnesses that velocity and
acceleration really are their derivatives. They cannot be unrelated arrays
with convenient names. `SecondLaw` is a proposition about such a motion, a
mass, and a force. A selected model must supply a proof that its candidate
motion satisfies that law. It is not added as a new Lean axiom.

With positive mass and zero force on an interval, the separate
`Frames.local_first_law` theorem proves constant velocity and affine position
on that interval. The chosen reference structure belongs to the modeling
context; moving frames and their inertial properties have separate definitions
in [Frames.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/Frames.lean).
This connects the physical statement to actual objects, hypotheses, and a
checkable conclusion.

## Read the result without collapsing its meanings

| Field | Question answered |
| --- | --- |
| `moment_projection.moments` | What exact values were calculated? |
| `dimensions` | Which independent checks completed, failed, or remain pending? |
| `guarantee` | Did the required non-budget evidence checks pass? |
| `acceptance` | Are explicit caller budgets satisfied, or were none requested? |
| `overall` | Does this request meet all of its required dimensions? |
| `theorem_certificates` | Which exact claims/checker/environment were bound to proofs? |
| `contracts` | Which bound relates which observation in which views and domain? |

`execution_state="completed"` is not synonymous with `verdict="pass"`.
With no checker, exact arithmetic may complete while derivation remains
pending. A strict budget can fail while the link theorem continues to pass.
Neither case should erase independently established results.

## Change a question explicitly

`with_acceptance(bundle, policy(...))` creates a revised immutable Bundle.
`revise_bundle` can replace selected payloads and re-pin downstream references.
An old assessment is stale for changed semantic inputs. `replay` checks the
stored assessment's integrity and inputs, then actually re-evaluates it; merely
rehashing a result does not replay its proof.

## Where to add your own contribution

Start with a complete physical statement and a useful observation. Reuse a
theorem by its full type and discharge the necessary premises. For a new
representation or solver, define its semantics and an explicit checked link.
The [independent community package](https://github.com/SciMate-AI/PhysHorizon/tree/main/examples/community_package)
shows how to register a resource, builder, adapter, and checker without
editing the built-in catalogue. The [development Skill](../contributing/agent-development.md)
guides coding assistants through the same process.
