import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest
import zipfile

skill = Path(__file__).resolve().parents[1] / "skills/ai-cross-factory"
sys.path.insert(0, str(skill))
from scripts.project import changes, manifest, validate, speech, read
from scripts.review import events


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.d = read(skill / "scripts/demo.json")
        self.src = self.root / "course.json"
        self.src.write_text(json.dumps(self.d))

    def call(self, *args):
        subprocess.run(
            [sys.executable, skill / "scripts/factory.py", *args],
            cwd=self.root,
            check=True,
        )

    def test_bad_input(self):
        s = self.d["scenes"]
        s[0]["id"] = s[1]["id"]
        with self.assertRaises(ValueError):
            validate(self.d)
        s[0]["audio"] = "../private.wav"
        with self.assertRaises(ValueError):
            manifest(self.d, self.root)

    def test_change(self):
        s = self.d["scenes"][0]
        s["audio"] = "local.wav"
        path = self.root / s["audio"]
        path.write_bytes(b"a")
        before = manifest(self.d, self.root)
        s["voice"] = "AI"
        self.assertEqual(speech(self.d, s), "诶爱")
        result = changes(before, manifest(self.d, self.root))
        self.assertEqual(
            result["changed"], {"input": ["subtitles", "voice", "review_stale_audio"]}
        )
        path.write_bytes(b"b")
        self.assertEqual(
            changes(before, manifest(self.d, self.root))["changed"],
            {"input": ["audio", "subtitles", "voice"]},
        )

    def test_inspector(self):
        log = "freeze_start: 1.4\nsilence_start: 4\nscd.time: 2.10\nscd.time: 2.2\n"
        self.assertEqual(
            events(log),
            [(1.4, "近静止"), (2.1, "画面突变"), (2.2, "连续切换"), (4.0, "低音量")],
        )

    def test_audience(self):
        self.call("record", self.src, "show")
        self.call("export", "show", "deliver")
        with zipfile.ZipFile(self.root / "deliver/student.zip") as z:
            self.assertEqual(set(z.namelist()), {"student.html", "quiz.html"})
            self.assertNotIn(
                self.d["scenes"][0]["prompt"], z.read("student.html").decode()
            )
        self.call("voice", self.src, "jobs")
        self.assertEqual(len(read(self.root / "jobs/jobs.json")), 2)
