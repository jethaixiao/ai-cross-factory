"""Frame-accurate synthesis and opt-in reuse of reviewed scene video."""

from pathlib import Path
import csv, math, subprocess as sp, tempfile, shutil
from .project import checksum, digest, media, read, write, speech


def run(*args):
    sp.run(["ffmpeg", "-nostdin", "-v", "error", *args], check=True)


def duration(path):
    return float(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                str(path),
            ]
        )
    )


def stamp(n):
    ms = round(n * 1000 / 30)
    return (
        f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    )


def render(d, root, out, chrome=False, reuse=None):
    from playwright.sync_api import sync_playwright

    scenes = d["scenes"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome" if chrome else None)
        page = browser.new_page(viewport=dict(width=1920, height=1080))
        page.goto((out / "student.html").as_uri())
        page.evaluate("document.fonts.ready")
        for i in range(len(scenes)):
            page.evaluate("j=>show(j)", i)
            if page.evaluate(
                "document.documentElement.scrollHeight>1080 || document.documentElement.scrollWidth>1920"
            ):
                raise ValueError(f"Slide {i + 1} overflows, split it")
            page.screenshot(path=str(out / f"{i:03}.png"))
        page.pdf(
            path=str(out / "handout.pdf"),
            print_background=True,
            prefer_css_page_size=True,
        )
        browser.close()
    if not any(s.get("audio") for s in scenes):
        if any(s.get("clip") for s in scenes):
            raise ValueError("Video needs audio in every scene")
        return
    if not all(s.get("audio") for s in scenes):
        raise ValueError("Supply audio in every scene")
    cache = read(reuse / "segments.json") if reuse else {}
    segments, parts, captions, cues = {}, [], [], []
    start = 0
    with (
        tempfile.TemporaryDirectory(dir=out) as tmp,
        (out / "timeline.csv").open("w", newline="") as f,
    ):
        writer = csv.writer(f)
        writer.writerow(
            [
                "id",
                "start_frame",
                "stop_exclusive",
                "speech_seconds",
                "video_reused",
                "clip_status",
            ]
        )
        for i, s in enumerate(scenes):
            k = s["id"]
            audio = media(root, s["audio"])
            pcm = sp.check_output(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-i",
                    str(audio),
                    "-ar",
                    "24000",
                    "-ac",
                    "1",
                    "-f",
                    "s16le",
                    "-",
                ]
            )
            if not pcm:
                raise ValueError("Empty audio " + k)
            # 24 kHz mono PCM / 30 fps * 2 bytes per sample
            n = math.ceil(len(pcm) / 1600) + 24
            visual = out / f"{i:03}.png"
            src = ["-loop", "1", "-framerate", "30", "-i", str(visual)]
            status = "slide"
            if s.get("clip"):
                visual = media(root, s["clip"])
                src = ["-i", str(visual)]
                delta = duration(visual) - n / 30
                status = f"cut {delta:.2f}s" if delta > 0 else f"hold {-delta:.2f}s"
            fingerprint = digest([checksum(visual), n, status, "1080p30-v1"])
            target = out / f"segment-{k}.mp4"
            old = cache.get(k, {})
            reused = False
            if reuse and old.get("key") == fingerprint:
                previous = reuse / target.name
                if previous.is_file() and checksum(previous) == old.get("sha256"):
                    shutil.copyfile(previous, target)
                    reused = True
            if not reused:
                run(
                    *src,
                    "-an",
                    "-vf",
                    "fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,"
                    "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,tpad=stop_mode=clone:stop=-1",
                    "-frames:v",
                    str(n),
                    "-pix_fmt",
                    "yuv420p",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    str(target),
                )
            if abs(duration(target) - n / 30) > 0.04:
                raise ValueError("Unexpected frame count " + k)
            segments[k] = dict(key=fingerprint, sha256=checksum(target))
            parts.append(f"file '{target.name}'")
            with (Path(tmp) / "audio.raw").open("ab") as track:
                track.write((bytes(14400) + pcm).ljust(n * 1600, b"\0"))
            writer.writerow(
                [k, start, start + n, round(len(pcm) / 48000, 4), reused, status]
            )
            captions.append(
                f"{i + 1}\n{stamp(start + 9)} --> {stamp(start + n - 15)}\n{s.get('caption', s.get('voice', s['body']))}\n"
            )
            if s.get("expect"):
                cues.append(
                    dict(
                        scene=k,
                        seconds=round(start / 30 + s.get("at", 0.3), 3),
                        within_scene=s.get("at", 0.3) < n / 30,
                        expected=s["expect"],
                        spoken=speech(d, s),
                    )
                )
            start += n
        write(out / "segments.json", segments)
        write(out / "cues.json", cues)
        (out / "lesson.srt").write_text("\n".join(captions), encoding="utf8")
        manifest = out / "concat.txt"
        manifest.write_text("\n".join(parts))
        run(
            "-f",
            "concat",
            "-i",
            str(manifest),
            "-f",
            "s16le",
            "-ar",
            "24000",
            "-ac",
            "1",
            "-i",
            str(Path(tmp) / "audio.raw"),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
            str(out / "lesson.mp4"),
        )
