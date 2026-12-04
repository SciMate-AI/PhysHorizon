"""Rebuild explicit profiles, model definitions and separate candidate requests."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon import MechanicalScene, newtonian


def uniform_model():
    return newtonian().particle(MechanicalScene.create("A body under a specified constant force."),"body",
        mass="2",position=["0","1","-1"],velocity=["1","0","2"],law=dict(kind="constant",force=["4","0","-2"]))


def spring_model():
    return newtonian(dimension=2).particle(MechanicalScene.create("A body in an isotropic spring model."),"body",
        mass="2",position=["1","-1"],velocity=["0","2"],law=dict(kind="hooke",stiffness="3"))


def particles_model():
    scene=MechanicalScene.create("Three particles modeled in the same inertial frame.",entity_ids=("a","b","c"))
    return newtonian(dimension=2).particles(scene,[
        dict(entity_id="a",mass="1",position=["0","0"],velocity=["1","0"],law=dict(kind="constant",force=["2","1"])),
        dict(entity_id="b",mass="2",position=["2","-1"],velocity=["-1","0"],law=dict(kind="constant",force=["-1","0"])),
        dict(entity_id="c",mass="3",position=["-1","2"],velocity=["0","1"],law=dict(kind="constant",force=["0","-1"]))])


def unknown_model():
    return newtonian().particle(MechanicalScene.create("The mass, initial state and force are not specified."),"body",
        mass=dict(kind="Symbolic",name="m",unit="kg"))


def build_uniform(): return uniform_model().request(duration="3")
def build_spring(): return spring_model().request(duration="3")
def build_particles(): return particles_model().request(duration="3")


if __name__=="__main__":
    out=Path(__file__).parent
    for name,build in (("uniform",build_uniform),("spring",build_spring),("particles",build_particles)):
        (out/(name+".bundle.json")).write_text(json.dumps(build().to_dict(),ensure_ascii=False,indent=2)+"\n")
    (out/"unknown.definition.json").write_text(json.dumps(unknown_model().to_dict(),ensure_ascii=False,indent=2)+"\n")
