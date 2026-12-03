#!/usr/bin/env python3
"""Reuse candidate producers, certify only through residual stability."""

import json
import importlib.util
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
_spec=importlib.util.spec_from_file_location("poisson_producer_builder",Path(__file__).with_name("build_bundle.py"))
_builder=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_builder)
build_poisson=_builder.build_poisson
from physhorizon.poisson import bernstein_candidate
from physhorizon.residual import convert_bundle


def build_residual(candidate=None,forcing=("0","6"),boundary=("0","0"),limits=None):
    return convert_bundle(build_poisson(forcing=forcing,candidate=candidate,boundary=boundary,limits=limits))


if __name__=="__main__":
    for filename,candidate in (("residual.bundle.json",None),
                               ("residual_exact.bundle.json",bernstein_candidate(["0","1/3","2/3","0"]))):
        result=build_residual(candidate)
        Path(__file__).with_name(filename).write_text(json.dumps(result.to_dict(),ensure_ascii=False,indent=2)+"\n")
        print(filename,result.semantic_digest)
