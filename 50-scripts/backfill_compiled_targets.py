from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import ROOT, WIKI_DIR, load_manifest, read_text, save_manifest, split_frontmatter


def normalize_raw_path(value: str) -> str:
    text = value.replace("\\", "/").strip()
    text = text.replace("10-raw/codex/", "10-raw/chats/codex/")
    text = text.replace("10-raw/claudecode/", "10-raw/chats/claudecode/")
    return text


def collect_episode_mapping() -> dict[str, list[str]]:
    mapping: dict[str, list[str]] = {}
    for path in (WIKI_DIR / "episodes").glob("*.md"):
        if path.name == "index.md":
            continue
        meta, _body = split_frontmatter(read_text(path))
        source_raw = str(meta.get("source_raw") or "").strip()
        if not source_raw:
            continue
        raw_path = normalize_raw_path(source_raw)
        mapping.setdefault(raw_path, []).append(path.relative_to(ROOT).as_posix())
    return mapping


def append_targets(mapping: dict[str, list[str]], raw_path: str, targets: list[str]) -> None:
    bucket = mapping.setdefault(raw_path, [])
    for target in targets:
        if target not in bucket:
            bucket.append(target)


def enrich_known_secondary_targets(mapping: dict[str, list[str]]) -> None:
    append_targets(
        mapping,
        "10-raw/chats/codex/2026/04/15/codex-thread-019d9004-604e-7871-ab4d-09ba138c99e2.md",
        [
            "20-wiki/profile/building-local-memoryvault-system.md",
            "20-wiki/truths/memoryvault-three-layer-architecture.md",
            "20-wiki/entities/memoryvault.md",
            "20-wiki/entities/milvus.md",
        ],
    )
    append_targets(
        mapping,
        "10-raw/chats/codex/2026/04/23/codex-thread-019db963-37d7-7f12-8a6e-524554049e31.md",
        [
            "20-wiki/truths/memory-read-on-demand.md",
            "20-wiki/entities/codex.md",
            "20-wiki/entities/claude.md",
            "20-wiki/entities/obsidian.md",
            "20-wiki/relations/user-uses-codex.md",
            "20-wiki/relations/user-uses-claude.md",
            "20-wiki/relations/user-uses-obsidian-for-memory.md",
            "20-wiki/relations/memoryvault-serves-codex.md",
            "20-wiki/relations/memoryvault-is-managed-with-obsidian.md",
        ],
    )


def rewrite_episode_raw_links() -> None:
    for path in (WIKI_DIR / "episodes").glob("*.md"):
        if path.name == "index.md":
            continue
        text = read_text(path)
        updated = text.replace("10-raw/codex/", "10-raw/chats/codex/")
        updated = updated.replace("10-raw/claudecode/", "10-raw/chats/claudecode/")
        updated = updated.replace("../../10-raw/codex/", "../../10-raw/chats/codex/")
        updated = updated.replace("../../10-raw/claudecode/", "../../10-raw/chats/claudecode/")
        if updated != text:
            path.write_text(updated, encoding="utf-8", newline="\n")


def main() -> int:
    rewrite_episode_raw_links()
    mapping = collect_episode_mapping()
    enrich_known_secondary_targets(mapping)
    manifest = load_manifest()
    for entry in manifest:
        raw_path = entry.get("raw_path", "")
        if raw_path in mapping:
            entry["compiled_targets"] = mapping[raw_path]
    save_manifest(manifest)
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
