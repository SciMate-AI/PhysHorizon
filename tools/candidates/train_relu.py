#!/usr/bin/env python3
"""Independent fixed-knot ReLU training via weak Dirichlet Ritz energy.

Reads an explicit JSON computation input, runs full-batch gradient descent, then
exports the rounded weights as exact decimals and an exact nodal reconstruction.
The verifier neither imports nor executes this producer.
"""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import platform
import sys


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def plus(a,b):
    return tuple((a[i] if i<len(a) else F(0))+(b[i] if i<len(b) else F(0)) for i in range(max(len(a),len(b))))


def times(a,b):
    c=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):c[i+j]+=x*y
    return tuple(c)


def main():
    raw=json.load(sys.stdin); nodes=tuple(F(x) for x in raw["nodes"]); knots=nodes[1:-1]
    left,right=map(F,raw["boundary"]); forcing=tuple(F(x) for x in raw["forcing"]); spec=raw["training_spec"]
    if (spec["objective"],spec["optimizer"],spec["initial_weights"]) != ("dirichlet_ritz_energy","full_batch_gradient_descent","zero"):
        raise ValueError("Unsupported training recipe")
    Q=spec["quadrature_points"]; eta=float(F(spec["learning_rate"])); rows=[]
    for j in range(Q):
        x=(j+.5)/Q
        phi=[max(0.,x-float(k))-x*(1-float(k)) for k in knots]
        dphi=[(1. if x>float(k) else 0.)-(1-float(k)) for k in knots]
        f=sum(float(c)*x**i for i,c in enumerate(forcing))
        rows.append((x,phi,dphi,f))
    # Precompute the quadratic loss/gradient using numerical quadrature.
    A=[[sum(d[i]*d[j] for _,_,d,_ in rows)/Q for j in range(len(knots))] for i in range(len(knots))]
    b=[sum(float(right-left)*d[i]-f*v[i] for _,v,d,f in rows)/Q for i in range(len(knots))]
    weights=[0.]*len(knots)
    def loss(w):
        return sum(.5*(float(right-left)+sum(a*b for a,b in zip(w,d)))**2-f*(float(left)+float(right-left)*x+sum(a*b for a,b in zip(w,v))) for x,v,d,f in rows)/Q
    initial=loss(weights)
    for _ in range(spec["steps"]):
        gradient=[sum(a*w for a,w in zip(row,weights))+bi for row,bi in zip(A,b)]
        weights=[w-eta*g for w,g in zip(weights,gradient)]
    final=loss(weights)
    gradient=[sum(a*w for a,w in zip(row,weights))+bi for row,bi in zip(A,b)]
    strings=[format(w,"."+str(spec["rounding_digits"])+"f") for w in weights]
    exact=tuple(F(x) for x in strings)
    # Enforce the two Dirichlet values algebraically after rounding.
    bias=left; slope=right-left-sum((w*(1-k) for w,k in zip(exact,knots)),F(0))
    values=tuple(bias+slope*x+sum((w*max(F(0),x-k) for w,k in zip(exact,knots)),F(0)) for x in nodes)
    reconstruction=(F(0),)
    for i,(x,y) in enumerate(zip(nodes,values)):
        term=(y,)
        for j,z in enumerate(nodes):
            if i!=j:term=tuple(v/(x-z) for v in times(term,(-z,F(1))))
        reconstruction=plus(reconstruction,term)
    result={"input_digest":"sha256:"+hashlib.sha256(canonical(raw)).hexdigest(),
        "producer":{"adapter_id":"stdlib_relu_ritz_gd","version":"0.1.0","python_version":platform.python_version(),
                    "script_digest":"sha256:"+hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        "weights":{"architecture":"relu_single_hidden_fixed_knots","bias":str(bias),"slope":str(slope),
                   "neurons":[{"weight":w,"knot":str(k)} for w,k in zip(strings,knots)],"unit":"1"},
        "smooth_reconstruction":list(map(str,reconstruction)),
        "training_log":{"iterations":spec["steps"],"initial_loss":format(initial,".16g"),"final_loss":format(final,".16g"),
                        "gradient_linf":format(max(map(abs,gradient),default=0.),".16g"),"loss_role":"untrusted_training_diagnostic"}}
    print(json.dumps(result,ensure_ascii=False,sort_keys=True))


if __name__=="__main__":main()
