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
