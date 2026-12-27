"""Fingerprint-bound Microkernel structural interface.

The target repository is not imported or executed.
Its source digest is recorded in PACKAGE-HEADER.json.
"""

from .governance import validate_evidence_reference


def inspect_reference(reference):
    errors = validate_evidence_reference(reference)
    return {
        "component": "microkernel",
        "structural_errors": list(errors),
        "structurally_valid": not bool(errors),
        "issuer_authenticated": False,
        "evidence_admitted": False,
        "authority": "NONE",
        "execution": "NOT_PERFORMED",
    }
