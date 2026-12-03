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
from physhorizon import installed_index, evaluate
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
ready = LeanBackend().status()["available"]
if ready:
    from physhorizon import replay
    checked = evaluate(b)
    assert checked["overall"]["verdict"] == "pass", checked["overall"]
    assert replay(b,checked)["verdict"] == "pass"
elif os.environ.get("PHYSHORIZON_SMOKE_REQUIRE_LEAN") == "1":
    raise AssertionError(doctor())
print(json.dumps(dict(result="isolated_wheel_passed",resources=len(index.snapshot()["resources"]),
    source_modules=module_count,actual_lean_checked=ready,doctor=doctor())))
'''
        # Selecting the source project's backend is explicit and never implicit setup.
        if args.require_lean and "PHYSHORIZON_LEAN_PROJECT" not in env:
            env["PHYSHORIZON_LEAN_PROJECT"] = str(ROOT / "lean")
        env["PHYSHORIZON_SMOKE_REQUIRE_LEAN"] = "1" if args.require_lean else "0"
        subprocess.run([str(python),"-c",script],cwd=root,env=env,check=True)
        subprocess.run([str(python),"-m","physhorizon","doctor"],cwd=root,env=env,check=True)


if __name__ == "__main__":
    main()
