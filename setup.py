"""Include the pinned, source-only verification project in wheels and sdists."""
from pathlib import Path
import shutil
from setuptools import setup
from setuptools.command.build_py import build_py

ROOT = Path(__file__).resolve().parent


class BuildWithVerificationSources(build_py):
    def run(self):
        super().run()
        source = ROOT / "lean"
        target = Path(self.build_lib) / "physhorizon" / "_assets" / "lean"
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True)
        for name in ("lean-toolchain", "lakefile.toml", "lake-manifest.json",
                     "requirements.lock.json", "PhysHorizon.lean"):
            shutil.copy2(source / name, target / name)
        shutil.copytree(source / "PhysHorizon", target / "PhysHorizon",
                        ignore=shutil.ignore_patterns("*.olean*", "*.ilean", ".DS_Store"))
        schemas = Path(self.build_lib) / "physhorizon" / "_assets" / "schemas"
        schemas.mkdir(parents=True, exist_ok=True)
        for path in (ROOT / "schemas").glob("*.json"):
            shutil.copy2(path, schemas / path.name)


setup(cmdclass={"build_py": BuildWithVerificationSources})
