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
