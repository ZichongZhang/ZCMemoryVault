from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import CATALOG_PATH, WIKI_DIR, load_checkpoints, note_title, now_iso, read_text, save_checkpoints, split_frontmatter, write_text


def scan_entries() -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for path in sorted(WIKI_DIR.rglob("*.md")):
        meta, _body = split_frontmatter(read_text(path))
        relative = path.relative_to(WIKI_DIR).as_posix()
        folder = path.parent.name if path.parent != WIKI_DIR else "root"
        entries.append(
            {
                "path": relative,
                "folder": folder,
                "title": str(meta.get("title") or note_title(path)),
                "type": str(meta.get("type") or "note"),
                "updated": str(meta.get("updated") or ""),
                "is_index": "true" if path.name == "index.md" else "false",
            }
        )
    return entries


def main() -> int:
    entries = scan_entries()
    payload = {"generated_at": now_iso(), "entries": entries}
    write_text(CATALOG_PATH, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    checkpoints = load_checkpoints()
    checkpoints["last_catalog_build"] = now_iso()
    save_checkpoints(checkpoints)
    print(CATALOG_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
