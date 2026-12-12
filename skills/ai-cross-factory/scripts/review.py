"""Produce review candidates, never a publication clearance."""

from html import escape
import re, subprocess as sp
from .media import run, duration
from .project import read, write


def events(log):
    rows = []
    for name, label in [("freeze_start", "近静止"), ("silence_start", "低音量")]:
        for match in re.finditer(name + r"[:=]\s*([\d.]+)", log):
            rows.append((float(match[1]), label))
    cuts = sorted(float(x) for x in re.findall(r"scd\.time:\s*([\d.]+)", log))
    for i, t in enumerate(cuts):
        rows.append((t, "连续切换" if i and t - cuts[i - 1] < 0.25 else "画面突变"))
    return sorted(rows)


def inspect(src, out, lang=None, cues=None):
    with (out / "review.log").open("w") as log:
        sp.run(
            [
                "ffmpeg",
                "-nostdin",
                "-hide_banner",
                "-nostats",
                "-i",
                str(src),
                "-map",
                "0:v:0",
                "-map",
                "0:a:0?",
                "-vf",
                "scale=320:-2,scdet=threshold=6,freezedetect=n=-50dB:d=4",
                "-af",
                "silencedetect=n=-42dB:d=1.5,ebur128=peak=true:framelog=verbose",
                "-f",
                "null",
                "-",
            ],
            stderr=log,
            check=True,
        )
    log = (out / "review.log").read_text(errors="replace")
    length = duration(src)
    rows = events(log)
    if "Audio:" not in log:
        rows.append((0, "未发现音轨"))
    if lang:
        if not re.fullmatch("[a-zA-Z_+0-9]+", lang):
            raise ValueError("OCR language code")
        for i in range(0, int(length) + 1, 5):
            if i >= length:
                break
            frame = sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-ss",
                    str(i),
                    "-i",
                    str(src),
                    "-frames:v",
                    "1",
                    "-f",
                    "image2pipe",
                    "-vcodec",
                    "png",
                    "-",
                ]
            )
            if not frame:
                continue
            text = sp.check_output(
                ["tesseract", "stdin", "stdout", "-l", lang], input=frame
            ).decode()
            if re.search(
                r"[\w.-]+@[\w.-]+\.\w+|1[3-9]\d{9}|/Users/|/home/|的机器人", text
            ):
                rows.append((i, "可能存在隐私信息"))
    if cues:
        for c in read(cues):
            t = float(c["seconds"])
            label = (
                "对照讲解与画面"
                if c.get("within_scene", True) and 0 <= t < length
                else "检查点越界"
            )
            rows.append(
                (
                    t,
                    label
                    + " · "
                    + c["scene"]
                    + " · "
                    + c["expected"]
                    + " / "
                    + c["spoken"],
                )
            )
    rows.sort()
    write(out / "events.json", rows)
    loud = re.findall(r"I:\s+([-\d.inf]+) LUFS", log)
    html = [
        "<meta charset=utf-8><title>审片记录</title><style>body{max-width:920px;margin:5vh auto;font:18px/1.65 system-ui;background:#f5f6fa;color:#102344}article{background:white;padding:22px;margin:18px 0;border-left:6px solid #1648c5}img{width:100%;margin-top:12px}</style>",
        "<h1>审片记录 · 内部使用</h1>",
        f"{length:.2f} 秒 · {len(rows)} 个检查点 · "
        + (loud[-1] + " LUFS" if loud else "响度未知"),
        "<p>抽帧仅显示前 48 项。结合原视频复核前后五秒。"
        + ("OCR 每五秒抽样。" if lang else "未启用 OCR。")
        + "零命中不代表可以公开。</p>",
    ]
    for i, (t, label) in enumerate(rows):
        html.append(
            f"<article><b>{int(t // 60):02}:{t % 60:05.2f}</b>　" + escape(label)
        )
        if i < 48 and 0 <= t < length:
            path = out / f"frame-{i}.jpg"
            run(
                "-ss",
                str(t),
                "-i",
                str(src),
                "-frames:v",
                "1",
                "-vf",
                "scale=900:-2",
                str(path),
            )
            if path.exists():
                html.append(f'<img src="{path.name}">')
        html.append("</article>")
    (out / "review.html").write_text("".join(html), encoding="utf8")
