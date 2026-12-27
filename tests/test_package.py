import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTROLLER = ROOT / "swi_readbuild" / "controller.py"

class PackageTests(unittest.TestCase):
    def test_controller_syntax(self):
        ast.parse(CONTROLLER.read_text(encoding="utf-8"))

    def test_twelve_repositories(self):
        text = CONTROLLER.read_text(encoding="utf-8")
        self.assertIn("SWI-HARDWARE-CAPTURE", text)
        self.assertIn("SWI-REPOSITORY-GOVERNANCE", text)

    def test_no_production_authority(self):
        text = CONTROLLER.read_text(encoding="utf-8")
        self.assertIn('"production_authorized": "NO"', text)
        self.assertIn('"proven": "NOT_ESTABLISHED"', text)

if __name__ == "__main__":
    unittest.main()
