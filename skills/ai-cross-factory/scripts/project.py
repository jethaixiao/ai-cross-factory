"""Stable scene identities, local media constraints and hand-off manifests."""

from pathlib import Path
import hashlib, json, re, math

HERE = Path(__file__).resolve().parent
THEMES = ["paper", "night", "jade"]


def write(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def digest(value):
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()


def media(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise ValueError("Media must use relative paths")
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Media outside project")
    return path


def checksum(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def validate(d):
    def required(obj, *fields):
        for k in fields:
            if not isinstance(obj.get(k), str) or not obj[k].strip():
                raise ValueError("Missing text: " + k)

    required(d, "title")
    if (
        d.get("theme", "paper") not in THEMES
        or not isinstance(d.get("scenes"), list)
        or not d["scenes"]
    ):
        raise ValueError("Expected theme paper/night/jade and nonempty scenes")
    seen = set()
    for i, s in enumerate(d["scenes"], 1):
        required(s, "title", "body")
        k = s.setdefault("id", f"s{i:03}")
        if (
            not isinstance(k, str)
            or not re.fullmatch("[a-z][a-z0-9_-]{0,47}", k)
            or k in seen
        ):
            raise ValueError(f"Invalid or duplicate scene id {k}")
        seen.add(k)
        for field in (
            "caption",
            "voice",
            "audio",
            "clip",
            "role",
            "action",
            "prompt",
            "reading",
            "expect",
            "material",
        ):
            if field in s:
                required(s, field)
        if (
            type(s.get("at", 0)) not in (int, float)
            or not math.isfinite(s.get("at", 0))
            or s.get("at", 0) < 0
        ):
            raise ValueError("Invalid cue time")
    for k, v in d.get("lexicon", {}).items():
        if not k or not isinstance(v, str) or not v:
            raise ValueError("Invalid pronunciation")
    for q in d.get("quiz", []):
        required(q, "question", "why")
        opts = q.get("options")
        if (
            not isinstance(opts, list)
            or not all(isinstance(x, str) and x.strip() for x in opts)
            or len(set(opts)) != len(opts)
            or len(opts) < 2
            or type(q.get("answer")) != int
            or not 0 <= q["answer"] < len(opts)
        ):
            raise ValueError("Invalid quiz: " + q["question"])
    return d


def speech(d, s):
    text = s.get("voice", s["body"])
    words = d.get("lexicon", {})
    if not words:
        return text
    pattern = "|".join(re.escape(k) for k in sorted(words, key=len, reverse=True))
    return re.sub(pattern, lambda m: words[m.group()], text)


def manifest(d, root):
    items = {}
    for s in d["scenes"]:
        entry = {
            "slides": digest(
                [d["title"], d.get("theme"), s["title"], s["body"], s.get("reading")]
            ),
            "voice": digest(
                [
                    speech(d, s),
                    s.get("role"),
                    d.get("voices", {}).get(s.get("role", "讲师")),
                ]
            ),
            "subtitles": digest(s.get("caption", s.get("voice", s["body"]))),
            "director": digest(
                [s.get(k) for k in ["action", "material", "prompt", "expect", "at"]]
            ),
        }
        for k in ["audio", "clip"]:
            if s.get(k):
                path = media(root, s[k])
                entry[k] = checksum(path) if path.is_file() else "missing"
        items[s["id"]] = entry
    return {
        "version": 1,
        "order": list(items),
        "scenes": items,
        "quiz": digest(d.get("quiz", [])),
    }


def changes(old, new):
    report = {}
    for k in sorted(set(old["scenes"]) | set(new["scenes"])):
        a, b = old["scenes"].get(k), new["scenes"].get(k)
        if not a or not b:
            report[k] = ["added" if b else "removed"]
            continue
        fields = sorted(x for x in set(a) | set(b) if a.get(x) != b.get(x))
        if "voice" in fields and "audio" in b and "audio" not in fields:
            fields.append("review_stale_audio")
        if fields:
            report[k] = fields
    return dict(
        changed=report,
        order_changed=old["order"] != new["order"],
        quiz_changed=old["quiz"] != new["quiz"],
    )


def voice_pack(d, out):
    jobs = []
    for s in d["scenes"]:
        jobs.append(
            dict(
                id=s["id"],
                role=s.get("role", "讲师"),
                text=speech(d, s),
                target=s["id"] + ".wav",
            )
        )
    write(out / "jobs.json", jobs)
    return jobs
