"""9N placeholder. Protocol semantics are intentionally unspecified."""

PROTOCOL_ID = "9N"
SPECIFICATION_STATUS = "NOT_SPECIFIED"
ROTATION_ENABLED = False
AUTHORITY = "NONE"


def inspect_protocol():
    return {
        "protocol_id": PROTOCOL_ID,
        "specification_status": SPECIFICATION_STATUS,
        "rotation_enabled": ROTATION_ENABLED,
        "key_generation": "NOT_DEFINED",
        "private_key_generation": "NOT_PERFORMED",
        "key_rotation": "NOT_PERFORMED",
        "authority": AUTHORITY,
        "result": "HOLD",
        "reason": "9N_PROTOCOL_SPECIFICATION_REQUIRED",
    }
