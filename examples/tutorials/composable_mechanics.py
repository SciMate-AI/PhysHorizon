# [start:example]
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
# [end:example]
