#!/usr/bin/env python3
"""Install a wheel into a fresh environment and exercise it outside the checkout."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import venv

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("--require-lean", action="store_true")
    args = parser.parse_args()
    wheel = args.wheel.resolve()
    with tempfile.TemporaryDirectory(prefix="physhorizon-wheel-") as temp:
        root = Path(temp)
        venv.create(root / "env", with_pip=True)
        python = root / "env" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        subprocess.run([str(python),"-m","pip","install","--no-deps",str(wheel)],cwd=root,env=env,check=True)
        script = r'''
import json, os
from pathlib import Path
from physhorizon import installed_index, evaluate, MechanicalScene, newtonian, Observer
from physhorizon.engine import default_registry
from physhorizon.installation import doctor, source_project, source_fingerprint, materialize_project
from physhorizon.lean_backend import LeanBackend
s = source_project()
assert s.parent.name == "_assets", s
module_count = len(list((s / "PhysHorizon").glob("*.lean")))
assert module_count > 0
assert (s.parent / "schemas/bundle.schema.json").is_file()
assert not (s / ".lake").exists()
copy = Path.cwd() / "verification-source"
materialize_project(s,copy)
assert source_fingerprint(s) == source_fingerprint(copy)
index = installed_index()
b = index.prepare("core.certified_theorems/scalar_triangle",{})
a = evaluate(b,default_registry(lean=False))
assert a["overall"]["execution_state"] == "pending"
assert a["dimensions"]["model_consistency"]["verdict"] == "pass"
scene = MechanicalScene.create("An explicitly chosen spring representation.")
definition = newtonian(dimension=2).particle(scene,"body",mass="2",
    position=["1","-1"],velocity=["0","2"],law=dict(kind="hooke",stiffness="3"))
assert not any(item.kind == "candidate_solution" for item in definition.artifacts)
spring = index.prepare("mechanics.core_models/adapter",dict(definition=definition.to_dict(),duration="3"))
assert spring.get("scenario").ref == scene.artifacts[1].ref
pending = evaluate(spring,default_registry(lean=False))
assert pending["dimensions"]["model_consistency"]["verdict"] == "pass"
assert pending["overall"]["execution_state"] == "pending"
ready = LeanBackend().status()["available"]
models_checked = 0
library_checked = False
if ready:
    from physhorizon import replay
    checked = evaluate(b)
    assert checked["overall"]["verdict"] == "pass", checked["overall"]
    assert replay(b,checked)["verdict"] == "pass"
    system_scene = MechanicalScene.create("Two particles.",entity_ids=("a","b"))
    system = newtonian(dimension=1).particles(system_scene,[
        dict(entity_id="a",mass="1",position=["0"],velocity=["1"],law=dict(kind="constant",force=["2"])),
        dict(entity_id="b",mass="2",position=["2"],velocity=["-1"],law=dict(kind="constant",force=["-1"]))])
    registry = default_registry()
    observer = Observer.cartesian(dimension=2,origin=["0","0"],velocity=["0","0"],acceleration=["1","0"])
    composed = index.prepare("mechanics.core_models/adapter",dict(definition=definition.observed_by(observer).to_dict(),duration="3"))
    for bundle in (spring,system.request(duration="3"),composed):
        assessment = evaluate(bundle,registry)
        assert assessment["overall"]["verdict"] == "pass", assessment["overall"]
        assert assessment["acceptance"] is None
        assert assessment["theorem_certificates"][0]["result"]["details"]["audit"]["kernel_checked"]
        assert replay(bundle,assessment,default_registry())["verdict"] == "pass"
        models_checked += 1
    library = index.prepare("mechanics.viscous_channel/actual_navier_stokes",{})
    assessment = evaluate(library,registry)
    assert assessment["overall"]["verdict"] == "pass", assessment["overall"]
    assert assessment["acceptance"] is None
    assert len(assessment["theorem_certificates"]) == 1
    assert assessment["theorem_certificates"][0]["result"]["details"]["audit"]["kernel_checked"]
    assert replay(library,assessment,default_registry())["verdict"] == "pass"
    library_checked = True
elif os.environ.get("PHYSHORIZON_SMOKE_REQUIRE_LEAN") == "1":
    raise AssertionError(doctor())
print(json.dumps(dict(result="isolated_wheel_passed",resources=len(index.snapshot()["resources"]),
    source_modules=module_count,actual_lean_checked=ready,shared_models_checked=models_checked,
    mechanics_library_checked=library_checked,doctor=doctor())))
'''
        # Selecting the source project's backend is explicit and never implicit setup.
        if args.require_lean and "PHYSHORIZON_LEAN_PROJECT" not in env:
            env["PHYSHORIZON_LEAN_PROJECT"] = str(ROOT / "lean")
        env["PHYSHORIZON_SMOKE_REQUIRE_LEAN"] = "1" if args.require_lean else "0"
        subprocess.run([str(python),"-c",script],cwd=root,env=env,check=True)
        subprocess.run([str(python),"-m","physhorizon","doctor"],cwd=root,env=env,check=True)


if __name__ == "__main__":
    main()
