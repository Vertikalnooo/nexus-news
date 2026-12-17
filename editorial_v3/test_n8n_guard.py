"""Run the offline JavaScript n8n contract checks in unittest CI."""
from pathlib import Path
import shutil
import subprocess
import unittest


class N8nGuard(unittest.TestCase):
    def test_javascript_gate(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not installed; run the JS contract suite separately")
        result = subprocess.run(
            [node, str(Path(__file__).with_name("test_n8n_guard.js"))],
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS total 19", result.stdout)
