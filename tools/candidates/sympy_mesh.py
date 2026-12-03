#!/usr/bin/env python3
"""Independent multi-cell P1 producer; reads one exact JSON problem on stdin.

Run with the optional solver virtualenv. SymPy assembles integrals and solves
the nodal system, then interpolates a smooth reconstruction from those nodes.
The PhysHorizon verifier never imports or trusts this program.
"""

import hashlib
import json
from pathlib import Path
import sys

import sympy as s


def main():
    raw=json.load(sys.stdin)
    if set(raw)!={"nodes","forcing","boundary"}:raise ValueError("Expected nodes, forcing and boundary")
    def exact(v):
        if type(v)is not str:raise ValueError("Encode every number as an exact string")
        return s.Rational(v)
    nodes=list(map(exact,raw["nodes"]));forcing=list(map(exact,raw["forcing"]))
    left,right=map(exact,raw["boundary"])
    if not 3<=len(nodes)<=17 or nodes[0]!=0 or nodes[-1]!=1 or any(a>=b for a,b in zip(nodes,nodes[1:])):
        raise ValueError("Expected a positive interval mesh on [0,1]")
    x=s.Symbol("x");f=sum(v*x**i for i,v in enumerate(forcing));n=len(nodes)
    K=s.zeros(n);F=s.zeros(n,1)
    for i,(a,b)in enumerate(zip(nodes,nodes[1:])):
        basis=((b-x)/(b-a),(x-a)/(b-a))
        for j,phi in enumerate(basis):
            F[i+j]+=s.integrate(f*phi,(x,a,b))
            for k,psi in enumerate(basis):K[i+j,i+k]+=s.integrate(s.diff(phi,x)*s.diff(psi,x),(x,a,b))
    rhs=F[1:-1,0]-K[1:-1,0]*left-K[1:-1,n-1]*right
    values=[left]+list(K[1:-1,1:-1].inv()*rhs)+[right]
    p=s.Poly(s.interpolate(list(zip(nodes,values)),x),x)
    result={"representation":"P1_nodal","values":list(map(str,values)),
        "smooth_reconstruction":[str(p.nth(i))for i in range(max(0,p.degree())+1)],
        "producer":{"adapter_id":"external.sympy_p1_mesh","version":"0.1.0","sympy_version":s.__version__,
            "script_digest":"sha256:"+hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "input":raw,"method":"exact_integral_P1_assembly_linear_solve_nodal_interpolation"}}
    json.dump(result,sys.stdout,indent=2);sys.stdout.write("\n")


if __name__=="__main__":main()
