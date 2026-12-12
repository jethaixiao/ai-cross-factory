"""MCP over stdio. No user-selectable filesystem paths."""

from mcp.server.fastmcp import FastMCP
from tempfile import TemporaryDirectory
from pathlib import Path
from .project import validate, speech, changes
from .deck import build

server = FastMCP("AI Cross Factory")


@server.tool()
def plan_course(course: dict) -> list:
    """Validate a course and return ordered speaker jobs with pronunciation applied."""
    d = validate(course)
    return [
        dict(id=s["id"], role=s.get("role", "讲师"), text=speech(d, s))
        for s in d["scenes"]
    ]


@server.tool()
def student_deck(course: dict) -> str:
    """Return standalone student HTML as text. No media files are opened."""
    with TemporaryDirectory() as tmp:
        build(validate(course), Path(tmp))
        return (Path(tmp) / "student.html").read_text(encoding="utf8")


@server.tool()
def compare_courses(before: dict, after: dict) -> dict:
    """Compare two acf manifest objects."""
    return changes(before, after)
