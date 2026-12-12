"""Command line entry point, also runnable from a copied skill."""

import argparse
import sys
from pathlib import Path
import shutil
import subprocess as sp
import zipfile

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "scripts"
from .project import HERE, read, write, validate, manifest, changes, voice_pack
from .deck import build
from .media import render
from .review import inspect


def main():
    p = argparse.ArgumentParser(prog="acf")
    sub = p.add_subparsers(dest="mode", required=True)
    sub.add_parser("mcp", help="stdio, in-memory course tools")
    sub.add_parser("init").add_argument("project", type=Path)
    for name, aliases in [
        ("build", ["slides", "record"]),
        ("render", []),
        ("plan", []),
        ("diff", []),
        ("voice", []),
        ("check", ["inspect"]),
        ("export", []),
    ]:
        cmd = sub.add_parser(name, aliases=aliases)
        cmd.set_defaults(mode=name)
        cmd.add_argument("source", type=Path)
        cmd.add_argument("out", type=Path, help="new output directory")
        if name == "render":
            cmd.add_argument("--chrome", action="store_true")
            cmd.add_argument("--reuse", type=Path)
        if name == "voice":
            cmd.add_argument("--say", action="store_true", help="macOS local voice")
        if name == "diff":
            cmd.add_argument("--before", type=Path, required=True)
        if name == "check":
            cmd.add_argument("--ocr", metavar="LANG")
            cmd.add_argument("--cues", type=Path)
    a = p.parse_args()
    if a.mode == "mcp":
        from .server import server

        server.run(transport="stdio")
        return
    if a.mode == "init":
        a.project.mkdir(parents=True)
        shutil.copyfile(HERE / "demo.json", a.project / "course.json")
        return
    src = a.source.resolve(strict=True)
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    if a.mode == "check":
        inspect(src, out, a.ocr, a.cues)
        return
    if a.mode == "export":
        if not (src / "student.html").is_file():
            raise ValueError("Expected a build directory")
        with zipfile.ZipFile(out / "student.zip", "x", zipfile.ZIP_DEFLATED) as z:
            for f in [
                "student.html",
                "handout.pdf",
                "quiz.html",
                "lesson.mp4",
                "lesson.srt",
                "000.png",
            ]:
                if (src / f).is_file() and not (src / f).is_symlink():
                    z.write(src / f, f)
        return
    d = validate(read(src))
    m = manifest(d, src.parent)
    write(out / "manifest.json", m)
    if a.mode == "diff":
        write(out / "changes.json", changes(read(a.before), m))
    elif a.mode == "plan":
        write(
            out / "plan.json",
            [
                {
                    k: v
                    for k, v in s.items()
                    if k
                    in ["id", "title", "expect", "material", "action", "prompt", "at"]
                }
                for s in d["scenes"]
            ],
        )
    elif a.mode == "voice":
        jobs = voice_pack(d, out)
        if a.say:
            if any(s.get("clip") for s in d["scenes"]):
                raise ValueError("Use jobs.json and bind clips manually")
            for s, job in zip(d["scenes"], jobs):
                voice = d.get("voices", {}).get(job["role"])
                s["audio"] = s["id"] + ".aiff"
                sp.run(
                    ["say", "-o", str(out / s["audio"])]
                    + (["-v", voice] if voice else [])
                    + ["-f", "-"],
                    input=job["text"].encode(),
                    check=True,
                )
            write(out / "course.json", d)
    else:
        build(d, out)
        if a.mode == "render":
            render(d, src.parent, out, a.chrome, a.reuse)


if __name__ == "__main__":
    main()
