"""Optional end-to-end test. Install render and mcp extras, Chromium and FFmpeg."""

import asyncio
import csv
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import wave
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from playwright.sync_api import sync_playwright
from shutil import which


async def rpc(d):
    async with stdio_client(
        StdioServerParameters(command=which("acf"), args=["mcp"])
    ) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            assert len((await session.list_tools()).tools) == 3
            result = await session.call_tool("student_deck", {"course": d})
            assert not result.isError and d["title"] in result.content[0].text
            assert d["scenes"][0]["prompt"] not in result.content[0].text


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)

    def acf(*args):
        sp.run(["acf", *args], cwd=tmp, check=True)

    acf("init", "demo")
    data = json.loads((root / "demo/course.json").read_text(encoding="utf8"))
    asyncio.run(rpc(data))
    with wave.open(str(root / "tone.wav"), "wb") as f:
        f.setparams((1, 2, 24000, 0, "NONE", ""))
        f.writeframes(bytes(48000))
    for s in data["scenes"]:
        s["audio"] = "tone.wav"
    src = root / "course.json"
    src.write_text(json.dumps(data))
    flags = ["--chrome"] if os.getenv("ACF_CHROME") else []
    acf("render", src, "output", *flags)
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome" if flags else None)
        p = b.new_page()
        p.goto((root / "output/coach.html").as_uri())
        p.click("#mark")
        p.keyboard.press("ArrowRight")
        assert p.locator(".dark:visible").count() == 1
        p.keyboard.press("ArrowRight")
        assert p.locator(".copy:visible").count() == 1
        p.click("#retry")
        with p.expect_download() as download:
            p.click("#save")
        assert [
            m["type"]
            for m in json.loads(download.value.path().read_text(encoding="utf8"))
        ] == ["开始", "重录"]
        b.close()
    acf("check", "output/lesson.mp4", "review", "--cues", "output/cues.json")
    assert (root / "review/review.html").exists()
    data["scenes"][1]["body"] = "Changed"
    src.write_text(json.dumps(data))
    acf("render", src, "second", "--reuse", "output", *flags)
    with (root / "second/timeline.csv").open() as f:
        assert [r["video_reused"] for r in csv.DictReader(f)] == ["True", "False"]
    print("MCP, director, MP4, review and partial render passed")
