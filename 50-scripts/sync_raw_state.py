from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import CHAT_DIR, MANIFEST_PATH, NOTE_IMPORTED_DIR, NOTE_INBOX_DIR, ROOT, load_manifest, now_iso, read_text, render_frontmatter, save_manifest, sha256_file, slugify, split_frontmatter, write_text


def import_inbox_file(path: Path) -> Path:
    target = NOTE_IMPORTED_DIR / f"{slugify(path.stem)}-{path.stem[-6:] if len(path.stem) >= 6 else 'inbox'}.md"
    text = path.read_text(encoding="utf-8")
    meta = {
        "type": "raw-note",
        "source_type": "vault-inbox-note",
        "source_path": str(path),
        "created": now_iso()[:10],
        "updated": now_iso()[:10],
        "imported_at": now_iso(),
        "status": "new",
        "title": path.stem,
        "certainty": "explicit",
        "tags": ["raw", "note", "inbox"],
    }
    body = "# Note\n\n" + text.strip() + "\n"
    write_text(target, render_frontmatter(meta, body))
    return target


def scan_files() -> list[Path]:
    files: list[Path] = []
    if CHAT_DIR.exists():
        files.extend(sorted(CHAT_DIR.rglob("*.md")))
    if NOTE_INBOX_DIR.exists():
        for path in sorted(NOTE_INBOX_DIR.rglob("*")):
            if path.is_file() and path.suffix.lower() in {".md", ".txt"}:
                imported = import_inbox_file(path)
                files.append(imported)
    if NOTE_IMPORTED_DIR.exists():
        files.extend(sorted(NOTE_IMPORTED_DIR.rglob("*.md")))
    dedup: dict[str, Path] = {}
    for path in files:
        dedup[str(path)] = path
    return list(dedup.values())


def build_entry(path: Path, previous_by_key: dict[str, dict], previous_by_rel: dict[str, dict]) -> dict:
    rel = path.relative_to(ROOT).as_posix()
    meta, _body = split_frontmatter(read_text(path))
    digest = sha256_file(path)
    raw_kind = str(meta.get("type") or "raw-chat")
    raw_type = "chat" if raw_kind in {"raw-chat", "raw-conversation"} else raw_kind.replace("raw-", "")
    key = str(meta.get("thread_id") or meta.get("source_path") or meta.get("source_log") or rel)
    previous = previous_by_rel.get(rel) or previous_by_key.get(key)
    processed_sha = None if previous is None else previous.get("processed_sha")
    return {
        "raw_path": rel,
        "raw_type": raw_type,
        "agent": str(meta.get("agent") or ""),
        "thread_id": str(meta.get("thread_id") or ""),
        "source_type": str(meta.get("source_type") or ("chat-session" if raw_type == "chat" else "personal-note")),
        "sha256": digest,
        "updated_at": str(meta.get("updated") or now_iso()),
        "processed_sha": processed_sha,
        "compiled_at": None if previous is None else previous.get("compiled_at"),
        "dirty": processed_sha != digest,
        "summary": str(meta.get("summary") or meta.get("title") or path.stem),
        "source_path": str(meta.get("source_path") or ""),
        "source_log": str(meta.get("source_log") or ""),
        "compiled_targets": [] if previous is None else previous.get("compiled_targets", []),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="同步 raw 层状态并重建 manifest。")
    parser.add_argument("--prune-missing", action="store_true")
    args = parser.parse_args()

    previous = load_manifest()
    previous_by_rel = {entry.get("raw_path", ""): entry for entry in previous}
    previous_by_key = {}
    for entry in previous:
        key = entry.get("thread_id") or entry.get("source_path") or entry.get("source_log") or entry.get("raw_path")
        previous_by_key[str(key)] = entry

    entries = [build_entry(path, previous_by_key, previous_by_rel) for path in scan_files()]
    if not args.prune_missing:
        for entry in previous:
            if entry.get("raw_path") not in {item["raw_path"] for item in entries}:
                entries.append(entry)
    save_manifest(entries)
    print(MANIFEST_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
