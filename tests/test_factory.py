import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

S = Path(__file__).resolve().parents[1] / "skills/ai-cross-factory/scripts"


class FactoryTests(unittest.TestCase):
    def test_delivery(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d) / "course.json", Path(d) / "out"
            data = json.loads((S / "demo.json").read_text(encoding="utf8"))
            data["scenes"][0].update(
                body="<script>alert(1)</script>", prompt="PRIVATE_PROMPT"
            )
            src.write_text(json.dumps(data))
            cmd = [sys.executable, S / "factory.py", "build", src, out]
            subprocess.run(cmd, check=True)
            student = (out / "student.html").read_text(encoding="utf8")
            self.assertIn("&lt;script&gt;", student)
            self.assertNotIn("PRIVATE_PROMPT", student)
            self.assertIn(
                "PRIVATE_PROMPT", (out / "coach.html").read_text(encoding="utf8")
            )
            self.assertNotIn(
                data["quiz"][0]["why"], (out / "quiz.html").read_text(encoding="utf8")
            )
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
