from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import NOTE_IMPORTED_DIR, ROOT, load_manifest, normalize_text, now_iso, render_frontmatter, sha1_text, sha256_file, slugify, upsert_manifest, write_text


def imported_note_path(source: Path, title: str | None) -> Path:
    base = title or source.stem
    slug = slugify(base)
    suffix = sha1_text(str(source.resolve()))[:8]
    return NOTE_IMPORTED_DIR / f"{slug}-{suffix}.md"


def build_note_body(text: str) -> str:
    return "# Note\n\n" + normalize_text(text) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="导入外部个人笔记到 raw-note 层。")
    parser.add_argument("--source", required=True)
    parser.add_argument("--title")
    parser.add_argument("--source-type", default="personal-note")
    parser.add_argument("--certainty", choices=["explicit", "tentative"], default="explicit")
    parser.add_argument("--tags", nargs="*", default=[])
    args = parser.parse_args()

    source = Path(args.source)
    if not source.exists():
        raise FileNotFoundError(f"找不到源笔记：{source}")

    text = source.read_text(encoding="utf-8")
    target = imported_note_path(source, args.title)
    previous = next((entry for entry in load_manifest() if entry.get("raw_path") == target.relative_to(ROOT).as_posix()), None)

    meta = {
        "type": "raw-note",
        "source_type": args.source_type,
        "source_path": str(source),
        "created": now_iso()[:10],
        "updated": now_iso()[:10],
        "imported_at": now_iso(),
        "status": "new",
        "title": args.title or source.stem,
        "certainty": args.certainty,
        "tags": sorted(set(["raw", "note", "imported"] + args.tags)),
    }
    write_text(target, render_frontmatter(meta, build_note_body(text)))
    digest = sha256_file(target)
    upsert_manifest(
        {
            "raw_path": target.relative_to(ROOT).as_posix(),
            "raw_type": "note",
            "agent": "",
            "thread_id": "",
            "source_type": args.source_type,
            "sha256": digest,
            "updated_at": now_iso(),
            "processed_sha": None if previous is None else previous.get("processed_sha"),
            "compiled_at": None if previous is None else previous.get("compiled_at"),
            "dirty": True,
            "summary": args.title or source.stem,
            "source_path": str(source),
            "compiled_targets": [] if previous is None else previous.get("compiled_targets", []),
        }
    )
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
