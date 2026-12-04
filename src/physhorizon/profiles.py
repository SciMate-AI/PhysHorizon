"""Explicit theory choices, expanded deterministically into modeling context.

A profile adopts conventions; it is neither a sourced observation nor proof of
a physical conclusion. Only implemented combinations can be selected.
"""
from dataclasses import dataclass

from .canonical import canonical_bytes, digest, loads, require_fields, require_text
from .errors import ValidationError

PROFILE_ID = "mechanics.newtonian"
PROFILE_VERSION = "0.1.0"
DEFAULTS = dict(spacetime="galilean", dimension=3, frame="inertial_cartesian",
                reference_frame_id="laboratory", unit_system="SI")


@dataclass(frozen=True)
class TheoryProfile:
    _data: bytes

    @classmethod
    def newtonian(cls, **overrides):
        unknown = overrides.keys() - DEFAULTS.keys()
        if unknown:
            raise ValidationError("unsupported_profile_choice", "Unknown profile choices: " + ", ".join(sorted(unknown)))
        choices = dict(DEFAULTS, **overrides)
        if (choices["spacetime"] != "galilean" or choices["frame"] != "inertial_cartesian"
                or choices["unit_system"] != "SI"):
            raise ValidationError("unsupported_profile_choice", "This profile implements Galilean inertial Cartesian SI coordinates")
        if type(choices["dimension"]) is not int or not 1 <= choices["dimension"] <= 4:
            raise ValidationError("unsupported_profile_choice", "The JSON mechanics compiler supports dimensions 1..4")
        require_text(choices["reference_frame_id"], "profile.reference_frame_id")
        return cls(canonical_bytes(dict(profile_id=PROFILE_ID, version=PROFILE_VERSION,
            defaults=DEFAULTS, overrides=overrides, choices=choices,
            adoption="explicit_modeling_choice")))

    @classmethod
    def from_dict(cls, value):
        require_fields(value, ("profile_id", "version", "defaults", "overrides", "choices", "adoption"))
        if type(value["overrides"]) is not dict:
            raise ValidationError("profile_mismatch", "Profile overrides must be an object")
        result = cls.newtonian(**value["overrides"])
        if value != result.to_dict():
            raise ValidationError("profile_mismatch", "The installed profile version or its expansion differs")
        return result

    def to_dict(self):
        return loads(self._data)

    @property
    def choices(self):
        return self.to_dict()["choices"]

    @property
    def digest(self):
        return digest(self.to_dict())

    def derive(self, **overrides):
        return self.newtonian(**dict(self.to_dict()["overrides"], **overrides))

    def particle(self, scene, entity_id, *, mass=None, position=None, velocity=None, law=None):
        from .mechanical_models import MechanicalModel
        return MechanicalModel.particle(self, scene, entity_id,
            mass=mass, position=position, velocity=velocity, law=law)

    def particles(self, scene, particles):
        from .mechanical_models import MechanicalModel
        return MechanicalModel.particles(self, scene, particles)

    def rigid_body(self, scene, entity_id, *, masses=None, points=None,
                   position=None, velocity=None, angular_velocity=None, force=None, torque=None):
        from .composed_mechanics import RigidModel
        return RigidModel.create(self,scene,entity_id,masses=masses,points=points,
            position=position,velocity=velocity,angular_velocity=angular_velocity,force=force,torque=torque)


def newtonian(**overrides):
    """Select a pinned Newtonian profile. No mass, force, state or tolerance defaults."""
    return TheoryProfile.newtonian(**overrides)


def newtonian_conventions(dimension):
    """Shared expansion for legacy builders; their exchange payloads stay stable."""
    return newtonian(dimension=dimension).choices
