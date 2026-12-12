# AI Cross Factory

[中文](README.md) · [Demo](https://github.com/jethaixiao/ai-cross-factory/releases/download/v0.2.0/director.mp4) · [Data model](skills/ai-cross-factory/scripts/course.schema.json)

Use one lesson file to produce offline student slides, instructor cues, copyable prompts, quizzes and a narrated video. Stable scene IDs let another agent resume production. The included example is a Chinese lesson about counting unique attendees.

![Student, instructor, quiz and review](docs/preview.png)

## Try it

Clone the repo and run from its root. Python 3.9+ is enough for HTML. The installer copies the skill to user directories. Replace both with codex or dsh for a single agent. Use --upgrade to back up an existing copy before replacing it.

```sh
python3 install.py both
python3 skills/ai-cross-factory/scripts/factory.py build skills/ai-cross-factory/scripts/demo.json draft
```

Open draft/student.html and draft/coach.html separately. Use arrow keys. In coach mode, start the timer when your external recorder starts. Mark actions and retakes, then export the marker list before closing. Keep instructor files private.

## Media and automation

Use Python 3.12, FFmpeg with libx264, ffprobe and a font supporting your course language.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install '.[render,mcp]'
python -m playwright install chromium
acf init demo
acf voice demo/course.json jobs
acf render demo/course.json proof
acf export proof delivery
```

Use a fresh output path each time. Installed Chrome users can skip browser setup and pass --chrome to render. Without audio the result includes HTML, PDF and PNGs. To create video, assign each scene a relative audio path using locally recorded or authorized synthesized speech. macOS users can run acf voice demo/course.json speech --say with installed voices and render speech/course.json. Optional clip files are muted and trimmed or held to match narration. Check timeline.csv before sharing.

```sh
acf render demo/course.json video
acf inspect video/lesson.mp4 audit --cues video/cues.json
acf diff demo/course.json delta --before video/manifest.json
acf render demo/course.json next --reuse video
```

The last two commands apply after editing. Check for stale audio and review reused segments. Review reports flag potential freezes, silence and sharp changes. Optional --ocr eng uses local Tesseract to sample a few sensitive patterns every five seconds. Never treat a clean report as proof of privacy or semantic alignment. Only use trusted media and prior outputs.

[Integration notes](docs/integration.md) · MIT. No model credentials required by the scripts.
