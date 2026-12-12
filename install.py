"""Copy the self-contained skill to the selected user directory."""

import argparse
from datetime import datetime
import os
from pathlib import Path
import shutil

p = argparse.ArgumentParser()
p.add_argument("agent", choices=["codex", "dsh", "agents", "both"])
p.add_argument(
    "--upgrade", action="store_true", help="back up old folder, then install"
)
args = p.parse_args()
home = Path.home()
source = Path(__file__).resolve().parent / "skills" / "ai-cross-factory"
for agent in ["codex", "dsh"] if args.agent == "both" else [args.agent]:
    key = {"codex": "CODEX_HOME", "dsh": "DSH_HOME", "agents": "DSH_AGENTS_HOME"}[agent]
    base = Path(os.environ.get(key) or home / ("." + agent)).expanduser()
    target = base / "skills" / source.name
    if target.is_symlink() or target.resolve() == source:
        raise SystemExit("Refusing to replace a symlink or the source directory")
    if target.exists():
        if not args.upgrade:
            raise SystemExit(
                f"Already installed at {target}. Use --upgrade to back it up first."
            )
        backup = base / "acf-backups" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup.parent.mkdir(parents=True, exist_ok=True)
        target.rename(backup)
        print("Backup", backup)
    shutil.copytree(
        source,
        target,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", ".venv"),
    )
    print("Installed", target)
