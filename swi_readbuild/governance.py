"""Non-authorizing SWI governance binding interfaces."""

from collections.abc import Mapping
import hashlib
import json
import re

AUTHORITY = "NONE"
PROVEN = "NOT_ESTABLISHED"
SEALED = "NO"
PRODUCTION_AUTHORIZED = "NO"

REQUIRED_EVIDENCE_FIELDS = (
    "evidence_id",
    "issuer",
    "digest_sha256",
    "observed_at_ms",
)

IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
SHA256_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")


def canonical_json(value):
    """Deterministic JSON encoding for supported JSON-compatible values."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def canonical_sha256(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def validate_identifier(value, field="identifier"):
    if not isinstance(value, str) or not IDENTIFIER_PATTERN.fullmatch(value):
        return (f"ERR_INVALID_{field.upper()}",)
    return ()


def validate_evidence_reference(reference):
    """Validate structure only; never authenticate or admit evidence."""
    if not isinstance(reference, Mapping):
        return ("ERR_REFERENCE_NOT_A_MAPPING",)

    errors = []

    for field in REQUIRED_EVIDENCE_FIELDS:
        value = reference.get(field)
        if value is None or value == "":
            errors.append("ERR_MISSING_" + field.upper())

    evidence_id = reference.get("evidence_id")
    if evidence_id not in (None, ""):
        errors.extend(validate_identifier(evidence_id, "evidence_id"))

    issuer = reference.get("issuer")
    if issuer not in (None, ""):
        errors.extend(validate_identifier(issuer, "issuer"))

    digest = reference.get("digest_sha256")
    if digest not in (None, ""):
        if not isinstance(digest, str) or not SHA256_PATTERN.fullmatch(digest):
            errors.append("ERR_INVALID_SHA256")

    observed = reference.get("observed_at_ms")
    if observed not in (None, ""):
        if (
            isinstance(observed, bool)
            or not isinstance(observed, int)
            or observed <= 0
        ):
            errors.append("ERR_INVALID_OBSERVED_AT")

    return tuple(dict.fromkeys(errors))


def validate_spine_record(record):
    """A missing or unestablished spine always remains untrusted."""
    if not isinstance(record, Mapping):
        return {
            "status": "HOLD",
            "reason": "ERR_SPINE_RECORD_NOT_A_MAPPING",
            "trusted": False,
        }

    if record.get("status") != "ESTABLISHED":
        return {
            "status": "HOLD",
            "reason": "SPINE_NOT_ESTABLISHED",
            "trusted": False,
        }

    required = ("spine_id", "policy_digest_sha256", "source_set_digest_sha256")
    for field in required:
        if not record.get(field):
            return {
                "status": "HOLD",
                "reason": "ERR_SPINE_FIELD_MISSING_" + field.upper(),
                "trusted": False,
            }

    for field in required[1:]:
        value = record[field]
        if not isinstance(value, str) or not SHA256_PATTERN.fullmatch(value):
            return {
                "status": "HOLD",
                "reason": "ERR_SPINE_DIGEST_" + field.upper(),
                "trusted": False,
            }

    if validate_identifier(record["spine_id"], "spine_id"):
        return {
            "status": "HOLD",
            "reason": "ERR_INVALID_SPINE_ID",
            "trusted": False,
        }

    return {
        "status": "STRUCTURALLY_VALID_NOT_AUTHENTICATED",
        "reason": "SPINE_AUTHENTICITY_NOT_ESTABLISHED",
        "trusted": False,
    }


def validate_admission_entry(record):
    """Admission interface is deliberately non-authorizing."""
    if not isinstance(record, Mapping):
        return {
            "status": "HOLD",
            "reason": "ERR_ADMISSION_RECORD_NOT_A_MAPPING",
            "admitted": False,
        }

    if record.get("status") != "ESTABLISHED":
        return {
            "status": "HOLD",
            "reason": "FOUNDATION_ADMISSION_ENTRY_NOT_ESTABLISHED",
            "admitted": False,
        }

    return {
        "status": "HOLD",
        "reason": "ADMISSION_IMPLEMENTATION_AND_AUTHORITY_NOT_VERIFIED",
        "admitted": False,
    }


def evaluate_request(evidence, spine, admission):
    """Evaluate structural gates. This function cannot grant authority."""
    errors = validate_evidence_reference(evidence)
    if errors:
        return {
            "result": "REFUSED",
            "reasons": list(errors),
            "admission": "NOT_RECORDED",
            "authorization": "NO",
            "execution": "NOT_PERFORMED",
        }

    spine_result = validate_spine_record(spine)
    if spine_result["status"] != "STRUCTURALLY_VALID_NOT_AUTHENTICATED":
        return {
            "result": "HOLD",
            "reasons": [spine_result["reason"]],
            "admission": "NOT_RECORDED",
            "authorization": "NO",
            "execution": "NOT_PERFORMED",
        }

    admission_result = validate_admission_entry(admission)
    return {
        "result": "HOLD",
        "reasons": [admission_result["reason"]],
        "admission": "NOT_RECORDED",
        "authorization": "NO",
        "execution": "NOT_PERFORMED",
    }
