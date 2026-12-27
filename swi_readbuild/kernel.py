"""SWI Kernel: controlled evaluation, without authority or execution."""

from .governance import (
    AUTHORITY,
    PRODUCTION_AUTHORIZED,
    evaluate_request,
)


def component_profile():
    return {
        "component_id": "kernel",
        "responsibility": "Non-authorizing governance orchestration",
        "authority": AUTHORITY,
        "production_authorized": PRODUCTION_AUTHORIZED,
    }


def evaluate(evidence, spine, admission):
    """Evaluate inputs and return a typed, non-authorizing result."""
    return evaluate_request(evidence, spine, admission)
