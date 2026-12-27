import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "continuous-read-build.sh"


class ContinuousRunnerV111Tests(unittest.TestCase):

    def test_runner_shell_syntax(self):
        result = subprocess.run(
            ["bash", "-n", str(SCRIPT)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_runner_uses_package_version(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn('VERSION="$(cat "$PKG/VERSION")"', source)
        self.assertIn('SWI_READ_BUILD_VERSION=$VERSION', source)

    def test_runner_stops_on_every_nonzero_exit(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn('if [ "$RC" -ne 0 ]; then', source)

    def test_runner_uses_foundation_workspace(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn(
            "SWI-FOUNDATION-BUILD-20261227T115043Z/repos",
            source,
        )

    def test_runner_has_separate_evidence_directory(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("runtime-evidence-v1.1.1", source)

    def test_runner_prevents_output_inside_workspace(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("EVIDENCE_OUTPUT_INSIDE_TARGET_WORKSPACE", source)

    def test_runner_never_executes_target_tests(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("pytest ", source)
        self.assertNotIn("unittest discover", source)


if __name__ == "__main__":
    unittest.main()
