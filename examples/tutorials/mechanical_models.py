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
