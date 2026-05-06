from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "10-raw"
CHAT_DIR = RAW_DIR / "chats"
NOTE_DIR = RAW_DIR / "notes"
NOTE_INBOX_DIR = NOTE_DIR / "inbox"
NOTE_IMPORTED_DIR = NOTE_DIR / "imported"
SOURCE_DIR = RAW_DIR / "sources"
WIKI_DIR = ROOT / "20-wiki"
STATE_DIR = ROOT / "40-state"
MANIFEST_PATH = STATE_DIR / "manifest.jsonl"
CHECKPOINTS_PATH = STATE_DIR / "checkpoints.json"
CATALOG_PATH = WIKI_DIR / "_catalog.json"
INDEX_VALIDATION_PATH = STATE_DIR / "index-validation.md"
COMPILE_QUEUE_PATH = STATE_DIR / "organize-queue.md"
COMPILE_JOURNAL_PATH = STATE_DIR / "compile-journal.md"
PROMOTION_CANDIDATES_PATH = STATE_DIR / "promotion-candidates.jsonl"
CAPTURE_CANDIDATES_PATH = STATE_DIR / "capture-candidates.jsonl"
MEMORY_LOCK_PATH = STATE_DIR / "memory.lock"
READ_SESSIONS_DIR = STATE_DIR / "read-sessions"
RUNS_DIR = STATE_DIR / "runs"


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def today_str() -> str:
    return now_iso()[:10]


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    ensure_parent(path)
    path.write_text(text, encoding="utf-8", newline="\n")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def sha1_text(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def normalize_text(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def parse_scalar(raw: str) -> Any:
    raw = raw.strip()
    if raw == "":
        return ""
    if raw == "true":
        return True
    if raw == "false":
        return False
    if raw == "null":
        return None
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        parts: list[str] = []
        current = []
        in_quote = False
        quote_char = ""
        for char in inner:
            if char in ("'", '"'):
                if in_quote and char == quote_char:
                    in_quote = False
                    quote_char = ""
                elif not in_quote:
                    in_quote = True
                    quote_char = char
            if char == "," and not in_quote:
                parts.append("".join(current).strip())
                current = []
                continue
            current.append(char)
        if current:
            parts.append("".join(current).strip())
        return [parse_scalar(part) for part in parts]
    if raw.startswith('"') and raw.endswith('"'):
        return json.loads(raw)
    if raw.startswith("'") and raw.endswith("'"):
        return raw[1:-1]
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    return raw


def dump_scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(dump_scalar(item) for item in value) + "]"
    text = str(value)
    if text == "" or any(char in text for char in ':#[]{}",'):
        return json.dumps(text, ensure_ascii=False)
    return text


def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        return {}, text
    match = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, flags=re.S)
    if not match:
        return {}, text
    raw_meta, body = match.groups()
    meta: dict[str, Any] = {}
    for line in raw_meta.splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip()] = parse_scalar(value)
    return meta, body


def render_frontmatter(meta: dict[str, Any], body: str) -> str:
    lines = ["---"]
    for key, value in meta.items():
        lines.append(f"{key}: {dump_scalar(value)}")
    lines.append("---")
    lines.append(body.rstrip() + "\n")
    return "\n".join(lines)


def load_manifest() -> list[dict[str, Any]]:
    if not MANIFEST_PATH.exists():
        return []
    entries: list[dict[str, Any]] = []
    for line in read_text(MANIFEST_PATH).splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        entries.append(json.loads(stripped))
    return entries


def save_manifest(entries: list[dict[str, Any]]) -> None:
    ensure_parent(MANIFEST_PATH)
    entries = sorted(entries, key=lambda item: item.get("raw_path", ""))
    text = "\n".join(json.dumps(item, ensure_ascii=False) for item in entries)
    if text:
        text += "\n"
    MANIFEST_PATH.write_text(text, encoding="utf-8", newline="\n")


def upsert_manifest(entry: dict[str, Any]) -> None:
    entries = load_manifest()
    target = entry["raw_path"]
    replaced = False
    for index, current in enumerate(entries):
        if current.get("raw_path") == target:
            entries[index] = entry
            replaced = True
            break
    if not replaced:
        entries.append(entry)
    save_manifest(entries)


def load_checkpoints() -> dict[str, Any]:
    if not CHECKPOINTS_PATH.exists():
        return {
            "last_catalog_build": None,
            "last_queue_prepare": None,
            "last_index_validation": None,
            "last_promotion_apply": None,
        }
    return json.loads(read_text(CHECKPOINTS_PATH))


def save_checkpoints(data: dict[str, Any]) -> None:
    write_text(CHECKPOINTS_PATH, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def note_title(path: Path) -> str:
    text = read_text(path)
    meta, body = split_frontmatter(text)
    title = meta.get("title")
    if isinstance(title, str) and title.strip():
        return title.strip()
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.stem


def obsidian_link(path: Path, title: str | None = None) -> str:
    relative = path.relative_to(WIKI_DIR).with_suffix("").as_posix()
    label = title or note_title(path)
    return f"[[{relative}|{label}]]"


def rel_path(target: Path, source_dir: Path) -> str:
    return Path(os.path.relpath(target, source_dir)).as_posix()


def slugify(text: str) -> str:
    lowered = text.strip().lower()
    lowered = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", lowered)
    lowered = re.sub(r"-{2,}", "-", lowered).strip("-")
    return lowered or "untitled"


def ensure_state_files() -> None:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    READ_SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    for path, default in (
        (MANIFEST_PATH, ""),
        (PROMOTION_CANDIDATES_PATH, ""),
        (CAPTURE_CANDIDATES_PATH, ""),
        (COMPILE_JOURNAL_PATH, "# Compile Journal\n\n"),
    ):
        if not path.exists():
            write_text(path, default)


def parse_markdown_links(text: str) -> list[str]:
    return re.findall(r"\[\[([^\]|#]+)", text)


def managed_block_replace(text: str, start_marker: str, end_marker: str, content: str) -> str:
    pattern = re.compile(
        re.escape(start_marker) + r".*?" + re.escape(end_marker),
        flags=re.S,
    )
    replacement = f"{start_marker}\n{content.rstrip()}\n{end_marker}"
    if pattern.search(text):
        return pattern.sub(replacement, text)
    text = text.rstrip() + "\n\n" + replacement + "\n"
    return text


def default_agents_target() -> Path:
    return ROOT / "95-deploy" / ".codex" / "AGENTS.md"
