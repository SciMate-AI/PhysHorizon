#!/usr/bin/env python3
"""Build distributions and reject missing verification sources or private assets."""
import argparse
import email
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()
    if not args.no_build:
        subprocess.run([sys.executable,"-m","build"],cwd=ROOT,check=True)
    version = re.search(r'^version = "([^"]+)"', (ROOT/"pyproject.toml").read_text(),re.M).group(1)
    if '__version__ = "'+version+'"' not in (ROOT/"src/physhorizon/__init__.py").read_text():
        raise AssertionError("Python package versions differ")
    if 'version = "'+version+'"' not in (ROOT/"lean/lakefile.toml").read_text():
        raise AssertionError("Lean package version differs")
    wheel = ROOT / "dist" / ("physhorizon-"+version+"-py3-none-any.whl")
    sdist = ROOT / "dist" / ("physhorizon-"+version+".tar.gz")
    with zipfile.ZipFile(wheel) as z:
        names=z.namelist()
        forbidden=[n for n in names if any(x in Path(n).parts for x in ("books",".lake",".physhorizon",".git")) or n.endswith((".pdf",".olean",".olean.private"))]
        assert not forbidden,forbidden
        for name in ("lean-toolchain","lakefile.toml","lake-manifest.json","requirements.lock.json","PhysHorizon.lean"):
            assert "physhorizon/_assets/lean/"+name in names,name
        modules=[n for n in names if n.startswith("physhorizon/_assets/lean/PhysHorizon/") and n.endswith(".lean")]
        expected_sources = {}
        for path in (ROOT / "lean/PhysHorizon").rglob("*.lean"):
            expected_sources["physhorizon/_assets/lean/" + path.relative_to(ROOT / "lean").as_posix()] = path
        assert set(modules) == set(expected_sources), "Wheel Lean module set differs from source"
        for name in ("lean-toolchain","lakefile.toml","lake-manifest.json","requirements.lock.json","PhysHorizon.lean"):
            expected_sources["physhorizon/_assets/lean/" + name] = ROOT / "lean" / name
        for path in (ROOT / "schemas").glob("*.json"):
            expected_sources["physhorizon/_assets/schemas/" + path.name] = path
        for path in (ROOT / "src/physhorizon").rglob("*.py"):
            expected_sources["physhorizon/" + path.relative_to(ROOT / "src/physhorizon").as_posix()] = path
        for name, path in expected_sources.items():
            assert name in names, name
            assert z.read(name) == path.read_bytes(), "Wheel contains stale source: " + name
        assert "physhorizon/_assets/schemas/bundle.schema.json" in names
        metadata=email.message_from_bytes(z.read(next(n for n in names if n.endswith(".dist-info/METADATA"))))
        assert metadata["License-Expression"]=="Apache-2.0"
        assert metadata["Description-Content-Type"]=="text/markdown"
        assert metadata["Version"]==version
        assert any(n.endswith("/licenses/LICENSE") for n in names)
    with tarfile.open(sdist) as t:
        entries=t.getnames()
        assert not [n for n in entries if any(x in Path(n).parts for x in ("books",".lake",".physhorizon",".git")) or n.endswith(".pdf")]
        for n in ("setup.py","lean/PhysHorizon.lean","lean/PhysHorizon/Discovery.lean","LICENSE"):
            assert any(p.endswith('/'+n) for p in entries),n
    subprocess.run([sys.executable,"-m","twine","check",str(wheel),str(sdist)],cwd=ROOT,check=True)
    print(json.dumps(dict(result="release_artifacts_passed",version=version,wheel=str(wheel.relative_to(ROOT)),
        sdist=str(sdist.relative_to(ROOT)),lean_modules=len(modules),wheel_bytes=wheel.stat().st_size,
        sdist_bytes=sdist.stat().st_size),indent=2))


if __name__=="__main__":main()
