"""Exact immutable observer and ideal affine-constraint components.

These define modeling choices, not candidate motions or evidence. General
smooth observers/constraints remain available through the Lean constructors.
"""
from dataclasses import dataclass
from fractions import Fraction

from .canonical import canonical_bytes, digest, loads, require_fields, require_text
from .errors import MissingParameter, ValidationError
from .geometry import identity, matmul, matvec, transpose
from .intervals import rational
from .quantities import QuantityValue


def quantity(value, unit):
    if value is None:
        return dict(kind="Unknown")
    if isinstance(value, Fraction):
        value = str(value)
    if type(value) is str:
        return dict(kind="Exact",value=str(rational(value)),unit=unit,epistemic_role="model_specification")
    if type(value) is dict and value.get("kind") == "Symbolic":
        require_fields(value,("kind","name","unit"))
        require_text(value["name"],"symbol.name")
        if value["unit"] != unit:
            raise ValidationError("unit_mismatch","Symbol requires "+unit)
        return loads(canonical_bytes(value))
    q = QuantityValue.from_dict(value)
    if q.kind != "Unknown" and q.unit != unit:
        raise ValidationError("unit_mismatch","Quantity requires "+unit)
    return loads(canonical_bytes(value))


def exact(value, unit, path):
    if value.get("kind") == "Symbolic":
        raise MissingParameter(path)
    return QuantityValue.from_dict(value).require_exact(path,unit)


def qvector(value, unit, n):
    if value is None or value == {"kind":"Unknown"}:
        return dict(kind="Unknown")
    if type(value) not in (list,tuple) or len(value) != n:
        raise ValidationError("vector_shape_mismatch","Vector must have "+str(n)+" components")
    return [quantity(x,unit) for x in value]


def values(value, unit, n, path):
    if type(value) is not list:
        raise MissingParameter(path)
    return tuple(exact(x,unit,path+"."+str(i)) for i,x in enumerate(value))


def inverse(a):
    """Untrusted exact Gaussian candidate; every inverse is subsequently proved."""
    n=len(a)
    rows=[list(row)+list(identity(n)[i]) for i,row in enumerate(a)]
    for j in range(n):
        pivot=next((i for i in range(j,n) if rows[i][j]),None)
        if pivot is None:
            raise ValidationError("constraint_rank_deficient","Constraint rows must be independent")
        rows[j],rows[pivot]=rows[pivot],rows[j]
        p=rows[j][j]; rows[j]=[x/p for x in rows[j]]
        for i in range(n):
            if i != j:
                c=rows[i][j];rows[i]=[x-c*y for x,y in zip(rows[i],rows[j])]
    return tuple(tuple(row[n:])for row in rows)


@dataclass(frozen=True)
class Observer:
    _data: bytes

    @classmethod
    def cartesian(cls, *, dimension=3, origin, velocity, acceleration, basis=None):
        if type(dimension) is not int or not 1 <= dimension <= 4:
            raise ValidationError("observer_dimension","Observer dimensions are 1..4")
        if basis is None:
            basis=[[str(x)for x in row]for row in identity(dimension)]
        return cls.from_dict(dict(version="0.1",kind="cartesian",dimension=dimension,
            origin=qvector(origin,"m",dimension),velocity=qvector(velocity,"m/s",dimension),
            acceleration=qvector(acceleration,"m/s^2",dimension),basis=basis))

    @classmethod
    def axial(cls, *, origin, velocity, acceleration, angular_rate):
        return cls.from_dict(dict(version="0.1",kind="axial",dimension=3,
            origin=qvector(origin,"m",3),velocity=qvector(velocity,"m/s",3),
            acceleration=qvector(acceleration,"m/s^2",3),angular_rate=quantity(angular_rate,"s^-1")))

    @classmethod
    def from_dict(cls, data):
        require_fields(data,("version","kind","dimension","origin","velocity","acceleration"),
                       ("basis","angular_rate"))
        n=data["dimension"]
        if data["version"]!="0.1" or type(n)is not int or not 1<=n<=4:
            raise ValidationError("observer_dimension","Unsupported observer version/dimension")
        p=dict(data)
        for key,unit in (("origin","m"),("velocity","m/s"),("acceleration","m/s^2")):
            p[key]=qvector(data[key],unit,n)
        if data["kind"]=="cartesian":
            require_fields(data,("version","kind","dimension","origin","velocity","acceleration","basis"))
            a=data["basis"]
            if type(a)not in (list,tuple) or len(a)!=n or any(type(row)not in (list,tuple)or len(row)!=n for row in a):
                raise ValidationError("observer_basis","Declare a square orthogonal basis")
            a=tuple(tuple(rational(x)for x in row)for row in a)
            if matmul(transpose(a),a)!=identity(n) or matmul(a,transpose(a))!=identity(n):
                raise ValidationError("observer_basis","Observer basis must be orthogonal")
            p["basis"]=[[str(x)for x in row]for row in a]
        elif data["kind"]=="axial" and n==3:
            require_fields(data,("version","kind","dimension","origin","velocity","acceleration","angular_rate"))
            p["angular_rate"]=quantity(data["angular_rate"],"s^-1")
        else:
            raise ValidationError("observer_kind","Supported observers are Cartesian and 3D axial")
        return cls(canonical_bytes(p))

    def to_dict(self): return loads(self._data)
    @property
    def digest(self): return digest(self.to_dict())
    @property
    def missing_parameters(self):
        p=self.to_dict();n=p["dimension"];missing=[]
        for key,unit in (("origin","m"),("velocity","m/s"),("acceleration","m/s^2"),("angular_rate","s^-1")):
            if key not in p:continue
            try:
                if key=="angular_rate":exact(p[key],unit,key)
                else:values(p[key],unit,n,key)
            except MissingParameter:missing.append(key)
        return tuple(missing)


@dataclass(frozen=True)
class AffineConstraint:
    _data: bytes

    @classmethod
    def create(cls, coefficients, velocity, *, position=None):
        """A v=b, optionally A q=c+t b; b and c are explicit SI quantities."""
        if type(coefficients)not in (list,tuple) or not coefficients:
            raise ValidationError("constraint_shape","Declare nonempty constraint rows")
        n=len(coefficients[0]) if type(coefficients[0])in (list,tuple) else 0
        return cls.from_dict(dict(version="0.1",kind="affine",dimension=n,
            coefficients=coefficients,velocity=qvector(velocity,"m/s",len(coefficients)),
            position=qvector(position,"m",len(coefficients)) if position is not None else None))

    @classmethod
    def from_dict(cls, data):
        require_fields(data,("version","kind","dimension","coefficients","velocity","position"))
        n=data["dimension"];a=data["coefficients"]
        if (data["version"]!="0.1" or data["kind"]!="affine" or type(n)is not int or not 1<=n<=4
                or type(a)not in (list,tuple) or not 1<=len(a)<=n
                or any(type(row)not in (list,tuple)or len(row)!=n for row in a)):
            raise ValidationError("constraint_shape","Declare 1..n dimensionless constant constraint rows")
        a=tuple(tuple(rational(x)for x in row)for row in a)
        inverse(matmul(a,transpose(a)))
        p=dict(data,coefficients=[[str(x)for x in row]for row in a],
            velocity=qvector(data["velocity"],"m/s",len(a)),
            position=None if data["position"] is None else qvector(data["position"],"m",len(a)))
        return cls(canonical_bytes(p))

    def to_dict(self):return loads(self._data)
    @property
    def digest(self):return digest(self.to_dict())
    @property
    def missing_parameters(self):
        p=self.to_dict();missing=[]
        for key,unit in (("velocity","m/s"),("position","m")):
            if p[key]is None:continue
            try:values(p[key],unit,len(p["coefficients"]),key)
            except MissingParameter:missing.append(key)
        return tuple(missing)
