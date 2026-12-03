"""Explicit epistemic roles and dependency auditing; bookkeeping is not proof.

No role is inferred from wording or time labels. Future observations are legal
inputs when declared as observations; solution-derived information cannot be
promoted to source facts or model assumptions through a dependency edge.
"""
from dataclasses import dataclass

from .canonical import canonical_bytes, digest, loads, require_fields, require_text
from .errors import ValidationError
from .ir import dependency_order

ROLES = ("given", "observed", "model_assumption", "unknown", "candidate", "derived")


@dataclass(frozen=True)
class StatementLedger:
    _data: bytes

    @classmethod
    def from_dict(cls, payload):
        require_fields(payload, ("schema_version", "context_id", "sources", "statements"))
        if payload["schema_version"] != "0.1":
            raise ValidationError("ledger_version", "Unsupported statement ledger")
        context = require_text(payload["context_id"], "$.context_id")
        sources = payload["sources"]
        if type(sources) is not list or any(type(s) is not str or not s for s in sources) or len(set(sources)) != len(sources):
            raise ValidationError("ledger_sources", "Source IDs must be unique nonempty strings")
        rows = payload["statements"]
        if type(rows) is not list:
            raise ValidationError("ledger_shape", "Statements must be a list")
        index = {}
        for row in rows:
            require_fields(row, ("id", "role", "statement", "dependencies", "source_ids", "evidence_ids"), ("phase",))
            key = require_text(row["id"], "$.statement.id")
            if key in index or row["role"] not in ROLES:
                raise ValidationError("ledger_role", "Duplicate statement ID or unknown role")
            require_text(row["statement"], "$.statement.statement")
            for field in ("dependencies", "source_ids", "evidence_ids"):
                xs = row[field]
                if type(xs) is not list or any(type(x) is not str or not x for x in xs) or len(set(xs)) != len(xs):
                    raise ValidationError("ledger_reference", "Ledger references must be unique IDs")
            if set(row["source_ids"]) - set(sources):
                raise ValidationError("ledger_source_missing", "A source ID is undeclared")
            role = row["role"]
            if role in ("given", "observed") and not row["source_ids"]:
                raise ValidationError("ledger_source_missing", "Input facts need explicit sources")
            if role == "derived" and not row["evidence_ids"]:
                raise ValidationError("ledger_evidence_missing", "Derived claims need evidence handles, checked separately")
            if role != "derived" and row["evidence_ids"]:
                raise ValidationError("ledger_role", "Proof evidence belongs to derived claims, not an input role")
            if role in ("unknown", "candidate") and row["dependencies"]:
                raise ValidationError("ledger_role", "Unknowns and candidates are declarations, not established inferences")
            if "phase" in row:
                require_text(row["phase"], "$.statement.phase")
            index[key] = row
        order = dependency_order({k:r["dependencies"] for k,r in index.items()})
        ancestry = {}
        for key in order:
            row = index[key]
            ancestry[key] = {key}.union(*(ancestry[d] for d in row["dependencies"]))
            roles = {index[d]["role"] for d in ancestry[key] - {key}}
            if row["role"] in ("given", "observed") and roles - {"given", "observed"}:
                raise ValidationError("source_information_leak", "Source facts cannot depend on a model choice or solution")
            if row["role"] == "model_assumption" and roles & {"derived", "candidate", "unknown"}:
                raise ValidationError("solution_information_leak", "A model premise cannot depend on a solution result")
        normalized = dict(schema_version="0.1", context_id=context, sources=sorted(sources),
            statements=[dict(index[k], dependencies=sorted(index[k]["dependencies"]),
                source_ids=sorted(index[k]["source_ids"]), evidence_ids=sorted(index[k]["evidence_ids"])) for k in sorted(index)])
        return cls(canonical_bytes(normalized))

    def to_dict(self):
        return loads(self._data)

    @property
    def digest(self):
        return digest(self.to_dict())

    def support(self, statement_id):
        data = self.to_dict(); index = {r["id"]:r for r in data["statements"]}
        if statement_id not in index:
            raise ValidationError("ledger_statement_missing", "Unknown statement ID")
        seen, todo = set(), [statement_id]
        while todo:
            key = todo.pop()
            if key in seen: continue
            seen.add(key); todo.extend(index[key]["dependencies"])
        by_role = {role:sorted(k for k in seen if index[k]["role"] == role) for role in ROLES}
        return dict(statement_id=statement_id, context_id=data["context_id"], ledger_digest=self.digest,
            dependencies_by_role=by_role, conditional_on=by_role["model_assumption"],
            unresolved=sorted(by_role["unknown"] + by_role["candidate"]),
            evidence_ids=sorted({e for k in seen for e in index[k]["evidence_ids"]}),
            evidence_checked=False, method="dependency_role_audit_not_mathematical_verification")

    def require_supported_inputs(self, statement_id):
        report = self.support(statement_id)
        if report["unresolved"]:
            raise ValidationError("unresolved_premise", "An unknown or candidate is not an established premise")
        return report
