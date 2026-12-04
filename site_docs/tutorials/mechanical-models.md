# Build models from shared mechanics

Use **PhysHorizon 0.24.0 or later** and its built pinned Lean project.
See [installation](../getting-started/installation.md) for PyPI and source setup.

A model describes all permitted motions before a solution has been found.
Choose a theory, select the modeled objects, and supply the problem's conditions.
PhysHorizon expands the common conventions and reuses the existing laws and
proofs. The trajectory you later propose is a separate object.

## A two-dimensional spring

Take mass 2 kg and stiffness 3 N/m, with initial position (1, −1) m and velocity
(0, 2) m/s. Select the Newtonian profile and a point-particle spring model:

```python
from physhorizon import MechanicalScene, newtonian, evaluate, replay
from physhorizon.lean_backend import LeanBackend

scene = MechanicalScene.create("A body represented by an isotropic spring model.")
profile = newtonian(dimension=2)
model = profile.particle(
    scene, "body", mass="2", position=["1", "-1"], velocity=["0", "2"],
    law={"kind": "hooke", "stiffness": "3"},
)
assert not any(a.kind == "candidate_solution" for a in model.artifacts)
bundle = model.request(duration="3")
assert bundle.get("scenario").ref == scene.artifacts[1].ref
assert bundle.get("candidate").payload["bodies"][0]["frequency_squared"] == "3/2"

assessment = evaluate(bundle)
replayed = replay(bundle, assessment)
if LeanBackend().status()["available"]:
    assert assessment["guarantee"]["verdict"] == "pass"
    assert assessment["acceptance"] is None
    assert replayed["verdict"] == "pass"
    statement = assessment["theorem_certificates"][0]["result"]["details"]["audit"]["statement"]
    assert "lagrangeModel" in statement and "hamiltonModel" in statement
    print("Checked: existence, all lawful trajectories, energy, and three representations.")
else:
    print("Model constructed; formal evidence remains pending until Lean is available.")

unknown = profile.particle(scene, "body")
assert "0.law" in unknown.missing_parameters
assert not any(a.kind == "candidate_solution" for a in unknown.artifacts)
```

The same code is in `examples/tutorials/mechanical_models.py`.

The candidate uses \(\omega=\sqrt{3/2}\), giving

\[
x(t)=\cos(\omega t),\qquad
y(t)=-\cos(\omega t)+\frac{2}{\omega}\sin(\omega t).
\]

Lean checks the exact square root and derivatives. Its expected proposition
also proves existence, agreement of every lawful trajectory on [0,3], energy
conservation, and equivalence of the Newton, Lagrange and Hamilton models under
the same context. The checker does not accept a trajectory merely because the
builder generated it. A changed initial value or frequency fails the proof.

## What the code objects mean

| Object | Meaning |
| --- | --- |
| `scene` | Original text, entity identities and sourced quantity slots; the text is retained without parsing |
| `profile` | Versioned adoption of Galilean time, inertial Cartesian coordinates and SI units, with dimension 2 explicitly selected |
| `model` | Positive mass, Hooke force and initial conditions, interpreted as a set of lawful motions |
| `bundle.get("candidate")` | The proposed analytic trajectory, created by the separate `request()` call |
| `assessment` | Results of the actual profile, model and proof checks, bound to these exact inputs |

Choosing Newtonian mechanics does not require re-entering its time and space
definitions. It also does not fill in a mass, an initial velocity, a force law
or an acceptance tolerance. A partial `model` remains useful as a definition;
its `missing_parameters` identify what this concrete compiler still needs.
Source quantity slots can supply known values. Explicit choices that contradict
those slots are rejected, and the original Scenario remains unchanged.

## Where the reuse happens

`Kinematics.lean` supplies the existing `Motion` type independently of a
particular force problem. `MechanicalModels.lean` supplies a small set of
constructors: context plus laws, particle problem, finite particle system,
natural Lagrangian and Hamiltonian representations, and a center projection.

The spring case supplies its potential and gradient. General representation
theorems then preserve the context and observation, while existing harmonic
motion and uniqueness theorems establish the solution. The constant-force case
uses the same model interface with a different potential. These cases share
one adapter and checker.

Advanced Lean users can provide arbitrary force predicates, differentiable
potentials, domains and observations to these constructors. They need not add
a JSON template for each new theorem. The concrete Python compiler currently
supports constant force and positive isotropic Hooke force in dimensions 1–4.

## A system and its center of mass

`profile.particles(scene, particles)` uses the same existing positive-mass
distribution objects. The finite-system compiler currently accepts constant
external forces, checks each candidate motion and its initial state, and
proves that the projected motion realizes a center-of-mass model.

The general Lean `centerRefinement` requires a proof that the total microscopic
force has the declared coarse form. Projection alone does not supply that
proof. This is where a new closure or Horizon-link result belongs. The
[dynamic links tutorial](dynamic-horizon.md) shows cases with hidden state and
memory.

Profiles record their version, defaults, overrides and expanded choices. A
different reference configuration changes the model's input graph and makes
previous evidence stale. Replay checks the current inputs and proof machinery.

For implementation details, see [code design](reading-the-code.md) and
[Python interfaces](../reference/interfaces.md).

See [composable mechanics](composable-mechanics.md) to combine a force model with
constraints and observers, or link a rigid model through its center of mass.
