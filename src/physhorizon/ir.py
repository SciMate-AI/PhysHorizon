"""Immutable semantic envelopes with pinned dependency references."""

from dataclasses import dataclass
import heapq
import json
from pathlib import Path
import re

from .canonical import canonical_bytes, digest, loads, require_fields, require_text
from .errors import ValidationError

IR_VERSION = "0.1"
_DIGEST = re.compile(r"sha256:[0-9a-f]{64}\Z")


@dataclass(frozen=True, order=True)
class ArtifactRef:
    id: str
    digest: str

    def __post_init__(self):
        require_text(self.id, "$.ref.id")
        if type(self.digest) is not str or not _DIGEST.fullmatch(self.digest):
            raise ValidationError("invalid_digest", "Expected sha256:<64 lowercase hex digits>")

    def to_dict(self):
        return {"id": self.id, "digest": self.digest}

    @classmethod
    def from_dict(cls, value):
        require_fields(value, ("id", "digest"))
        return cls(value["id"], value["digest"])


@dataclass(frozen=True)
class Artifact:
    # Byte storage prevents caller mutations of nested dicts after hashing.
    _semantic: bytes
    _metadata: bytes

    @classmethod
    def create(cls, artifact_id, kind, dialect, payload, input_refs=(), metadata=None):
        refs = tuple(input_refs)
        if any(not isinstance(ref, ArtifactRef) for ref in refs):
            raise ValidationError("invalid_reference", "input_refs must contain ArtifactRefs")
        refs = sorted(refs)
        if len({ref.id for ref in refs}) != len(refs):
            raise ValidationError("duplicate_reference", f"Duplicate input reference in {artifact_id}")
        require_text(artifact_id, "$.id")
        require_text(kind, "$.kind")
        require_text(dialect, "$.dialect")
        if type(payload) is not dict or (metadata is not None and type(metadata) is not dict):
            raise ValidationError("invalid_shape", "Payload and metadata must be JSON objects")
        semantic = {"schema_version": IR_VERSION, "id": artifact_id, "kind": kind,
                    "dialect": dialect, "input_refs": [ref.to_dict() for ref in refs], "payload": payload}
        return cls(canonical_bytes(semantic), canonical_bytes(metadata if metadata is not None else {}))

    @classmethod
    def from_dict(cls, value):
        require_fields(value, ("schema_version", "id", "kind", "dialect", "input_refs", "payload", "digest"), ("metadata",))
        if value["schema_version"] != IR_VERSION:
            raise ValidationError("unsupported_schema", f"Artifact schema: {value['schema_version']}")
        if type(value["input_refs"]) is not list:
            raise ValidationError("invalid_shape", "input_refs must be a list")
        if "metadata" in value and type(value["metadata"]) is not dict:
            raise ValidationError("invalid_shape", "Explicit metadata must be an object")
        result = cls.create(value["id"], value["kind"], value["dialect"], value["payload"],
                            [ArtifactRef.from_dict(ref) for ref in value["input_refs"]], value.get("metadata"))
        if value["digest"] != result.digest:
            raise ValidationError("digest_mismatch", f"Artifact content changed: {result.id}")
        return result

    @property
    def content(self):
        return json.loads(self._semantic)

    @property
    def id(self):
        return self.content["id"]

    @property
    def kind(self):
        return self.content["kind"]

    @property
    def dialect(self):
        return self.content["dialect"]

    @property
    def payload(self):
        return self.content["payload"]

    @property
    def input_refs(self):
        return tuple(ArtifactRef.from_dict(ref) for ref in self.content["input_refs"])

    @property
    def digest(self):
        return digest(self.content)

    @property
    def ref(self):
        return ArtifactRef(self.id, self.digest)

    def to_dict(self):
        return dict(self.content, digest=self.digest, metadata=json.loads(self._metadata))


def payload_references(value):
    """*_ref and *_refs are reserved for local artifact IDs in this profile."""
    result = set()
    if type(value) is dict:
        for key, item in value.items():
            if key.endswith("_ref"):
                result.add(require_text(item, f"$.payload.{key}"))
            elif key.endswith("_refs"):
                if type(item) is not list:
                    raise ValidationError("invalid_reference", f"{key} must be a list")
                result.update(require_text(ref, f"$.payload.{key}") for ref in item)
            else:
                result.update(payload_references(item))
    elif type(value) is list:
        for item in value:
            result.update(payload_references(item))
    return result


def dependency_order(dependencies):
    """Deterministic topological order; model relations remain in payloads."""
    remaining = {key: set(values) for key, values in dependencies.items()}
    reverse = {key: set() for key in remaining}
    for node, parents in remaining.items():
        for parent in parents:
            if parent not in reverse:
                raise ValidationError("missing_reference", f"{node} requires {parent}")
            reverse[parent].add(node)
    ready = [key for key, parents in remaining.items() if not parents]
    heapq.heapify(ready)
    ordered = []
    while ready:
        parent = heapq.heappop(ready)
        ordered.append(parent)
        for child in sorted(reverse[parent]):
            remaining[child].remove(parent)
            if not remaining[child]:
                heapq.heappush(ready, child)
    if len(ordered) != len(remaining):
        raise ValidationError("dependency_cycle", f"Cyclic dependencies: {sorted(key for key, parents in remaining.items() if parents)}")
    return tuple(ordered)


@dataclass(frozen=True)
class Bundle:
    artifacts: tuple
    request_ref: ArtifactRef

    def __post_init__(self):
        if type(self.artifacts) is not tuple or any(not isinstance(item, Artifact) for item in self.artifacts):
            raise ValidationError("invalid_shape", "Bundle.artifacts must be a tuple of Artifacts")
        if not isinstance(self.request_ref, ArtifactRef):
            raise ValidationError("invalid_reference", "request_ref must be an ArtifactRef")
        index = self.index
        if len(index) != len(self.artifacts):
            raise ValidationError("duplicate_id", "Bundle artifact IDs must be unique")
        graph = {}
        for artifact in self.artifacts:
            pinned = {ref.id: ref for ref in artifact.input_refs}
            undeclared = payload_references(artifact.payload) - pinned.keys()
            if undeclared:
                raise ValidationError("unpinned_reference", f"{artifact.id}: {sorted(undeclared)}")
            for ref in pinned.values():
                if ref.id not in index:
                    raise ValidationError("missing_reference", f"{artifact.id} requires {ref.id}")
                if index[ref.id].digest != ref.digest:
                    raise ValidationError("stale_reference", f"{artifact.id} pins an older version of {ref.id}")
            graph[artifact.id] = set(pinned)
        dependency_order(graph)
        self.resolve(self.request_ref)
        if index[self.request_ref.id].kind != "evaluation_request":
            raise ValidationError("wrong_reference_kind", "request_ref must select an evaluation_request")

    @property
    def index(self):
        return {artifact.id: artifact for artifact in self.artifacts}

    def resolve(self, ref):
        if ref.id not in self.index:
            raise ValidationError("missing_reference", f"Missing artifact: {ref.id}")
        artifact = self.index[ref.id]
        if artifact.digest != ref.digest:
            raise ValidationError("stale_reference", f"Changed artifact: {ref.id}")
        return artifact

    def get(self, artifact_id, kind=None):
        if artifact_id not in self.index:
            raise ValidationError("missing_reference", f"Missing artifact: {artifact_id}")
        result = self.index[artifact_id]
        if kind is not None and result.kind != kind:
            raise ValidationError("wrong_reference_kind", f"{artifact_id} must have kind {kind}")
        return result

    def closure(self, artifact_id):
        visited = set()
        pending = [artifact_id]
        while pending:
            current = pending.pop()
            if current not in visited:
                visited.add(current)
                pending.extend(ref.id for ref in self.get(current).input_refs)
        graph = {key: [ref.id for ref in self.get(key).input_refs] for key in visited}
        return dependency_order(graph)

    def to_dict(self):
        return {"schema_version": IR_VERSION,
                "artifacts": [artifact.to_dict() for artifact in sorted(self.artifacts, key=lambda item: item.id)],
                "request_ref": self.request_ref.to_dict()}

    @property
    def semantic_digest(self):
        # Audit-only metadata is not a mathematical input.
        content = self.to_dict()
        for artifact in content["artifacts"]:
            artifact.pop("metadata")
        return digest(content)

    @classmethod
    def from_dict(cls, value):
        require_fields(value, ("schema_version", "artifacts", "request_ref"))
        if value["schema_version"] != IR_VERSION:
            raise ValidationError("unsupported_schema", f"Bundle schema: {value['schema_version']}")
        if type(value["artifacts"]) is not list:
            raise ValidationError("invalid_shape", "artifacts must be a list")
        return cls(tuple(Artifact.from_dict(item) for item in value["artifacts"]), ArtifactRef.from_dict(value["request_ref"]))

    @classmethod
    def load(cls, path):
        return cls.from_dict(loads(Path(path).read_text(encoding="utf-8")))
