"""Explicit, pinned Lean installation for checkouts and installed wheels.

Evaluation never downloads or builds dependencies. This module is invoked only
by setup-lean or the source checkout's setup script.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

FILES = ("lean-toolchain", "lakefile.toml", "lake-manifest.json",
         "requirements.lock.json", "PhysHorizon.lean")


def source_project():
    checkout = Path(__file__).resolve().parents[2]
    if (checkout / "pyproject.toml").is_file() and (checkout / "lean/lean-toolchain").is_file():
        return checkout / "lean"
    return Path(__file__).resolve().parent / "_assets/lean"


def source_files(project):
    project = Path(project)
    return [project / name for name in FILES] + sorted((project / "PhysHorizon").glob("*.lean"))


def source_fingerprint(project):
    project = Path(project)
    files = source_files(project)
    if not files[-1].is_file() or not (project / "PhysHorizon").is_dir():
        raise RuntimeError("The distribution is missing the Lean verification sources")
    h = hashlib.sha256()
    for path in files:
        h.update(path.relative_to(project).as_posix().encode())
        h.update(bytes.fromhex(hashlib.sha256(path.read_bytes()).hexdigest()))
    return h.hexdigest()


def default_project():
    override = os.environ.get("PHYSHORIZON_LEAN_PROJECT")
    if override:
        return Path(override).expanduser().resolve()
    source = source_project()
    if source.name == "lean" and source.parent.name != "_assets":
        return source
    cache = Path(os.environ.get("PHYSHORIZON_CACHE_DIR",
                 str(Path(os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))) / "physhorizon"))).expanduser()
    return cache / ("lean-" + source_fingerprint(source)[:20])


def materialize_project(source, destination):
    """Copy only pinned source files; reject local changes rather than overwrite."""
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve():
        source_fingerprint(source)
        return destination
    source_fingerprint(source)
    files = source_files(source)
    expected = {p.relative_to(source).as_posix() for p in files}
    if destination.exists():
        extras = {p.relative_to(destination).as_posix() for p in (destination / "PhysHorizon").glob("*.lean")} - expected
        if extras:
            raise RuntimeError("The target contains additional Lean modules; choose a separate project directory")
    for path in files:
        target = destination / path.relative_to(source)
        if target.exists() and target.read_bytes() != path.read_bytes():
            raise RuntimeError("Existing verification source differs from this distribution: " + str(target))
    for path in files:
        target = destination / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(path, target)
    return destination


def environment():
    return dict(os.environ, PATH=str(Path.home() / ".elan/bin") + os.pathsep + os.environ.get("PATH", ""))


def setup_lean(project=None, build_only=False):
    destination = Path(project).expanduser().resolve() if project else default_project()
    source = source_project()
    if destination.resolve() != source.resolve():
        materialize_project(source, destination)
    lock = json.loads((destination / "requirements.lock.json").read_text())
    manifest = json.loads((destination / "lake-manifest.json").read_text())
    def run(arguments):
        print("Running: " + " ".join(map(str, arguments)), flush=True)
        subprocess.run(list(map(str, arguments)), cwd=destination, env=environment(), check=True)
    elan = Path.home() / ".elan/bin/elan"
    if not elan.is_file():
        if build_only:
            raise RuntimeError("Elan is missing; rerun without --build-only")
        if os.name == "nt":
            raise RuntimeError("Install elan first, or use the documented WSL installation")
        with tempfile.TemporaryDirectory(prefix="physhorizon-elan-") as temp:
            script = Path(temp) / "elan-init.sh"
            urllib.request.urlretrieve("https://raw.githubusercontent.com/leanprover/elan/v4.5.0/elan-init.sh", script)
            run(["sh", script, "-y", "--default-toolchain", "none", "--no-modify-path"])
    lake = elan.parent / "lake"
    if not build_only:
        run([elan, "toolchain", "install", lock["toolchain"]])
    packages = destination / ".lake/packages"
    packages.mkdir(parents=True, exist_ok=True)
    for package in manifest["packages"]:
        path = packages / package["name"]
        if not path.exists():
            if build_only:
                raise RuntimeError("Dependency is missing: " + package["name"])
            run(["git", "init", path])
            run(["git", "-C", path, "remote", "add", "origin", package["url"]])
            run(["git", "-C", path, "fetch", "--depth", "1", "origin", package["rev"]])
            run(["git", "-C", path, "checkout", "--detach", "FETCH_HEAD"])
        head = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
        dirty = subprocess.check_output(["git", "-C", str(path), "diff", "--name-only", "HEAD", "--",
            "*.lean", "*.toml", "*.json", "lean-toolchain"], text=True).strip()
        if head != package["rev"] or dirty:
            raise RuntimeError("Existing dependency differs from the lock: " + package["name"])
    if not build_only:
        # Explicit imports include the current library's entire Mathlib surface.
        run([lake, "exe", "cache", "get"])
    run([lake, "build", "PhysHorizon"])
    from .lean_backend import LeanBackend
    status = LeanBackend(project=destination, lake=lake).status()
    if not status["available"]:
        raise RuntimeError("Lean backend is not ready after build: " + status["reason"])
    return dict(status, project=str(destination))


def doctor():
    from . import __version__
    from .lean_backend import LeanBackend
    project = default_project()
    return dict(package_version=__version__, python=sys.version.split()[0],
                project=str(project), source_project=str(source_project()),
                lean=LeanBackend(project=project).status(),
                setup_command="physhorizon setup-lean", implicit_downloads=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--project", help="Explicit writable project directory")
    args = parser.parse_args(argv)
    print(json.dumps(setup_lean(args.project, args.build_only), indent=2))
