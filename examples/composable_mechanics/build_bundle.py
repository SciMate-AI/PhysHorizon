"""Small definitions built by composing shared mechanics components."""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon import MechanicalScene, newtonian, Observer, AffineConstraint


def observer(dimension=3, rotating=False):
    if rotating:
        return Observer.axial(origin=["0"]*3,velocity=["0"]*3,acceleration=["0"]*3,angular_rate="2")
    return Observer.cartesian(dimension=dimension,origin=["0"]*dimension,
        velocity=["1"]*dimension,acceleration=["1/2"]*dimension)


def particle(spring=False,dimension=3):
    scene=MechanicalScene.create("One body, interpreted by explicitly chosen Newtonian laws.")
    return newtonian(dimension=dimension).particle(scene,"body",mass="2",position=["1"]*dimension,
        velocity=["2"]*dimension,law=dict(kind="hooke",stiffness="3") if spring else dict(kind="constant",force=["4"]*dimension))


def spring_model(): return particle(spring=True).observed_by(observer())
def rotating_model(): return particle().observed_by(observer(rotating=True))


def constrained_model(with_observer=False):
    # x+y=2+4t. The specified external force produces a nonzero reaction.
    c=AffineConstraint.create([["1","1","0"]],["4"],position=["2"])
    m=particle().constrained(c)
    return m.observed_by(observer(rotating=True)) if with_observer else m


def rigid_model(with_observer=False):
    scene=MechanicalScene.create("A finite rigid mass distribution; angular velocity is an initial condition.")
    # Off-diagonal inertia makes a nonzero torque necessary for this steady spin.
    m=newtonian().rigid_body(scene,"body",masses=["1","1"],
        points=[["1","0","1"],["-1","0","-1"]],position=["0","1","0"],velocity=["1","0","0"],
        angular_velocity=["0","0","2"],force=["2","0","0"],torque=["0","-8","0"])
    return m.observed_by(observer(rotating=True)) if with_observer else m


def definitions():
    return {"spring_observer":spring_model(),"rotating_observer":rotating_model(),
        "affine_constraint":constrained_model(),"constraint_observer":constrained_model(True),
        "rigid":rigid_model(),"rigid_observer":rigid_model(True)}


def main():
    for name,model in definitions().items():
        path=Path(__file__).parent/(name+".bundle.json")
        path.write_text(json.dumps(model.request(duration="3").to_dict(),ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__": main()
