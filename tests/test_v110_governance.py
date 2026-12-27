import unittest

from swi_readbuild.governance import (
    canonical_json,
    canonical_sha256,
    evaluate_request,
    validate_evidence_reference,
    validate_identifier,
    validate_spine_record,
)
from swi_readbuild.kernel import component_profile
from swi_readbuild.microkernel_binding import inspect_reference
from swi_readbuild.rotary_key_9n import inspect_protocol


class GovernanceV110Tests(unittest.TestCase):

    def evidence(self):
        return {
            "evidence_id": "evidence-001",
            "issuer": "example-issuer",
            "digest_sha256": "a" * 64,
            "observed_at_ms": 1760000000000,
        }

    def test_valid_reference_is_structural_only(self):
        self.assertEqual(validate_evidence_reference(self.evidence()), ())

    def test_non_mapping_rejected(self):
        self.assertIn(
            "ERR_REFERENCE_NOT_A_MAPPING",
            validate_evidence_reference(None),
        )

    def test_boolean_timestamp_rejected(self):
        item = self.evidence()
        item["observed_at_ms"] = True
        self.assertIn("ERR_INVALID_OBSERVED_AT", validate_evidence_reference(item))

    def test_invalid_identifier_rejected(self):
        self.assertTrue(validate_identifier("../outside"))

    def test_canonical_json_stable(self):
        self.assertEqual(
            canonical_json({"b": 2, "a": 1}),
            canonical_json({"a": 1, "b": 2}),
        )

    def test_canonical_digest_stable(self):
        self.assertEqual(
            canonical_sha256({"a": 1}),
            canonical_sha256({"a": 1}),
        )

    def test_unknown_spine_is_hold(self):
        result = validate_spine_record({"status": "UNKNOWN"})
        self.assertEqual(result["status"], "HOLD")
        self.assertFalse(result["trusted"])

    def test_unestablished_admission_is_hold(self):
        result = evaluate_request(
            self.evidence(),
            {"status": "NOT_ESTABLISHED"},
            {"status": "NOT_ESTABLISHED"},
        )
        self.assertEqual(result["result"], "HOLD")
        self.assertEqual(result["authorization"], "NO")
        self.assertEqual(result["execution"], "NOT_PERFORMED")

    def test_invalid_evidence_is_refused(self):
        result = evaluate_request(
            None,
            {"status": "ESTABLISHED"},
            {"status": "ESTABLISHED"},
        )
        self.assertEqual(result["result"], "REFUSED")
        self.assertEqual(result["execution"], "NOT_PERFORMED")

    def test_microkernel_binding_has_no_authority(self):
        result = inspect_reference(self.evidence())
        self.assertTrue(result["structurally_valid"])
        self.assertFalse(result["issuer_authenticated"])
        self.assertFalse(result["evidence_admitted"])
        self.assertEqual(result["authority"], "NONE")

    def test_kernel_has_no_authority(self):
        self.assertEqual(component_profile()["authority"], "NONE")

    def test_9n_rotation_disabled(self):
        result = inspect_protocol()
        self.assertEqual(result["specification_status"], "NOT_SPECIFIED")
        self.assertFalse(result["rotation_enabled"])
        self.assertEqual(result["result"], "HOLD")


if __name__ == "__main__":
    unittest.main()
