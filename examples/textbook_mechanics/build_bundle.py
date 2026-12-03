#!/usr/bin/env python3
"""Rebuild admitted chapter theorems and explicit exact physical models."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.mechanics_extended_catalog import CATALOGS
from physhorizon.textbook_models import build_textbook_model

PARAMETERS = {
    "coupled_pair":dict(mass="1",stiffness="1",coupling="3/2",omega_symmetric="1",omega_antisymmetric="2",
        cos_symmetric="1",sin_symmetric="1/3",cos_antisymmetric="1/2",sin_antisymmetric="-1/4"),
    "symmetric_top":dict(equatorial_inertia="2",axial_inertia="3",precession_rate="1/2",transverse_spin="2/3",axial_spin="1"),
    "circular_kepler":dict(radius="2",angular_frequency="1/2",gravitational_parameter="2"),
    "free_hamilton_jacobi":dict(mass="3/2",momentum="2/3",initial_position="-1/4"),
    "noether_oscillator":dict(mass="2",stiffness="8",angular_frequency="2",cos_amplitude="1",sin_amplitude="1/3"),
}


def examples():
    from physhorizon.theory_catalog import build_catalog
    bundles={key.split(".")[-1]+".theorems.bundle.json":build_catalog(key) for key in CATALOGS}
    bundles.update({key+".bundle.json":build_textbook_model(key,values) for key,values in PARAMETERS.items()})
    return bundles


if __name__=="__main__":
    for name,bundle in examples().items():
        Path(__file__).with_name(name).write_text(json.dumps(bundle.to_dict(),ensure_ascii=False,indent=2)+"\n")
        print(name,bundle.semantic_digest)
