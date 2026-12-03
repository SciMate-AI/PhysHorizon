"""Explicit, immutable revisions with deterministic downstream re-pinning."""

from .canonical import digest
from .errors import ValidationError
from .ir import Artifact, Bundle, dependency_order


def revise_bundle(bundle, edits):
    """edits maps artifact IDs to complete replacement payloads, never callbacks."""
    if type(edits) is not dict or not set(edits) <= set(bundle.index):
        raise ValidationError("invalid_migration", "Revisions must select existing artifact IDs")
    rebuilt, changes = {}, []
    for identity in dependency_order({item.id: [ref.id for ref in item.input_refs] for item in bundle.artifacts}):
        old = bundle.get(identity)
        new = Artifact.create(old.id, old.kind, old.dialect, edits.get(identity, old.payload),
                              [rebuilt[ref.id].ref for ref in old.input_refs], old.to_dict().get("metadata"))
        rebuilt[identity] = new
        if old.ref != new.ref:
            changes.append({"before": old.ref.to_dict(), "after": new.ref.to_dict(), "direct_edit": identity in edits})
    updated = Bundle(tuple(rebuilt[item.id] for item in bundle.artifacts), rebuilt[bundle.request_ref.id].ref)
    body = {"schema_version": "0.1", "kind": "explicit_revision", "before": bundle.semantic_digest,
            "after": updated.semantic_digest, "changes": changes}
    return updated, dict(body, migration_digest=digest(body))


def with_acceptance(bundle, payload):
    request = bundle.resolve(bundle.request_ref)
    return revise_bundle(bundle, {request.payload["acceptance_ref"]: payload})[0]
