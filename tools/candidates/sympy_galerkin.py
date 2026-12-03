#!/usr/bin/env python3
"""Optional, independent SymPy producer. Stdout is exact candidate JSON.

Run in the isolated solver environment, never imported by the verifier. The
verifier does not use the Galerkin equations or solve an exact reference problem.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sympy as sp


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--order",type=int,default=2)
    parser.add_argument("--forcing",default="0,6",help="ascending exact coefficients")
    args=parser.parse_args()
    if not 1<=args.order<=6:parser.error("order must be 1..6")
    coefficients=[sp.Rational(s)for s in args.forcing.split(",")]
    x=sp.Symbol("x");load=sum(c*x**i for i,c in enumerate(coefficients))
    basis=[x**i*x*(1-x)for i in range(args.order)]
    stiffness=sp.Matrix([[sp.integrate(sp.diff(a,x)*sp.diff(b,x),(x,0,1))for b in basis]for a in basis])
    rhs=sp.Matrix([sp.integrate(load*a,(x,0,1))for a in basis])
    weights=stiffness.inv()*rhs
    polynomial=sp.Poly(sp.expand(sum(c*b for c,b in zip(weights,basis))),x)
    values=[str(polynomial.nth(i))for i in range(int(polynomial.degree())+1)]if not polynomial.is_zero else ["0"]
    candidate={"representation":"power_polynomial","coefficients":values,
        "producer":{"adapter_id":"external.sympy_galerkin","version":"0.1.0","sympy_version":sp.__version__,
            "script_digest":"sha256:"+hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "forcing_coefficients":[str(c)for c in coefficients],"order":args.order,
            "basis":"x^i*x*(1-x)","galerkin_coefficients":[str(c)for c in weights]}}
    print(json.dumps(candidate,sort_keys=True))


if __name__=="__main__":main()
