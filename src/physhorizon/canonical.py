"""Restricted JSON profile: no floats, duplicate keys or non-finite numbers.

Semantic numbers are integers or exact strings; this is not RFC 8785/JCS.
"""

import hashlib
import json

from .errors import ValidationError


def _validate(value, path="$"):
    if value is None or type(value) in (str, bool, int):
        return
    if isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _validate(item, f"{path}[{index}]")
        return
    if type(value) is dict and all(type(key) is str for key in value):
        for key, item in value.items():
            _validate(item, f"{path}.{key}")
        return
    raise ValidationError("noncanonical_value", "Use JSON values with exact numeric strings, not floats", path)


def canonical_bytes(value):
    _validate(value)
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (ValueError, UnicodeError) as error:
        raise ValidationError("invalid_json", str(error)) from error


def digest(value):
    return "sha256:" + hashlib.sha256(canonical_bytes(value)).hexdigest()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError("duplicate_key", f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _invalid_number(value):
    raise ValidationError("inexact_number", f"Encode {value} as an exact numeric string")


def loads(text):
    if type(text) not in (str, bytes, bytearray):
        raise ValidationError("invalid_json", "JSON input must be text or bytes")
    try:
        result = json.loads(text, object_pairs_hook=_pairs, parse_float=_invalid_number, parse_constant=_invalid_number)
        canonical_bytes(result)
        return result
    except (json.JSONDecodeError, UnicodeError) as error:
        raise ValidationError("invalid_json", str(error)) from error


def require_fields(value, required, optional=(), path="$"):
    if type(value) is not dict:
        raise ValidationError("invalid_shape", "Expected a JSON object", path)
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValidationError("invalid_fields", f"Missing fields: {sorted(missing)}; unknown fields: {sorted(extra)}", path)


def require_text(value, path):
    if type(value) is not str or not value:
        raise ValidationError("invalid_string", "Expected a nonempty string", path)
    return value
