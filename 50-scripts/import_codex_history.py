from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import CHAT_DIR, ROOT, load_manifest, normalize_text, render_frontmatter, sha256_file, upsert_manifest, write_text

CODEX_HOME = Path.home() / ".codex"
SESSIONS_DIR = CODEX_HOME / "sessions"
ARCHIVED_DIR = CODEX_HOME / "archived_sessions"


def collect_logs(include_archived: bool) -> list[tuple[str, Path]]:
    logs: list[tuple[str, Path]] = []
    if SESSIONS_DIR.exists():
        for path in SESSIONS_DIR.rglob("*.jsonl"):
            logs.append(("sessions", path))
    if include_archived and ARCHIVED_DIR.exists():
        for path in ARCHIVED_DIR.rglob("*.jsonl"):
            logs.append(("archived_sessions", path))
    return sorted(logs, key=lambda item: str(item[1]))


def extract_text(content_items: list[dict]) -> str:
    parts: list[str] = []
    for item in content_items or []:
        if item.get("type") in {"input_text", "output_text"}:
            text = item.get("text")
            if isinstance(text, str) and text.strip():
                parts.append(text.strip())
    return "\n\n".join(parts).strip()


def parse_log(path: Path, source_kind: str) -> dict | None:
    session_id = path.stem
    session_ts = None
    cwd = ""
    messages: list[dict[str, str]] = []

    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue

        if record.get("type") == "session_meta":
            payload = record.get("payload", {})
            session_id = payload.get("id", session_id)
            session_ts = payload.get("timestamp", session_ts)
            cwd = payload.get("cwd", cwd)
            continue

        if record.get("type") != "response_item":
            continue
        payload = record.get("payload", {})
        if payload.get("type") != "message":
            continue
        role = payload.get("role")
        if role not in {"user", "assistant"}:
            continue
        if role == "assistant" and payload.get("phase") == "commentary":
            continue

        text = normalize_text(extract_text(payload.get("content", [])))
        if not text:
            continue

        messages.append(
            {
                "timestamp": str(record.get("timestamp", "")),
                "role": role,
                "text": text,
            }
        )

    if not messages:
        return None

    return {
        "session_id": session_id,
        "session_timestamp": session_ts or messages[0]["timestamp"],
        "cwd": cwd,
        "source_kind": source_kind,
        "source_log": str(path),
        "messages": messages,
    }


def build_turns(messages: list[dict[str, str]]) -> list[dict[str, str]]:
    turns: list[dict[str, str]] = []
    current_user: dict[str, str] | None = None
    for message in messages:
        role = message["role"]
        text = message["text"]
        if role == "user":
            current_user = {"user": text, "assistant": ""}
            continue
        if role == "assistant" and current_user is not None:
            current_user["assistant"] = text if not current_user["assistant"] else current_user["assistant"] + "\n\n" + text
            turns.append(current_user)
            current_user = None
    return turns


def summary_from_turns(turns: list[dict[str, str]], fallback: str) -> str:
    if not turns:
        return fallback
    first_user = turns[0]["user"].replace("\n", " ").strip()
    return (first_user[:80] + "...") if len(first_user) > 80 else first_user


def target_path(session_timestamp: str, session_id: str) -> Path:
    dt = datetime.fromisoformat(session_timestamp.replace("Z", "+00:00"))
    year, month, day = dt.strftime("%Y"), dt.strftime("%m"), dt.strftime("%d")
    return CHAT_DIR / "codex" / year / month / day / f"codex-thread-{session_id}.md"


def render_body(summary: str, payload: dict, turns: list[dict[str, str]]) -> str:
    lines = [
        "# Session Summary",
        "",
        summary or "由历史导入生成。",
        "",
        "# Session Meta",
        "",
        f"- Session ID: `{payload['session_id']}`",
        f"- Source Kind: `{payload['source_kind']}`",
        f"- Source Log: `{payload['source_log']}`",
    ]
    if payload.get("cwd"):
        lines.append(f"- Workspace: `{payload['cwd']}`")
    lines.extend(["", "# Dialogue", ""])
    for index, turn in enumerate(turns, start=1):
        lines.extend(
            [
                f"## Turn {index:04d}",
                "",
                "### User",
                "",
                turn["user"],
                "",
                "### Assistant",
                "",
                turn["assistant"],
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def existing_manifest_map() -> dict[str, dict]:
    return {entry.get("raw_path", ""): entry for entry in load_manifest()}


def import_one(payload: dict, manifest_map: dict[str, dict]) -> Path | None:
    turns = build_turns(payload["messages"])
    if not turns:
        return None

    summary = summary_from_turns(turns, payload["session_id"])
    raw_path = target_path(payload["session_timestamp"], payload["session_id"])
    meta = {
        "type": "raw-chat",
        "agent": "codex",
        "thread_id": payload["session_id"],
        "created": payload["session_timestamp"],
        "updated": payload["session_timestamp"],
        "status": "imported",
        "summary": summary,
        "tags": ["raw", "chat", "codex-history", "imported"],
        "source_log": payload["source_log"],
        "source_kind": payload["source_kind"],
        "source_cwd": payload.get("cwd", ""),
    }
    write_text(raw_path, render_frontmatter(meta, render_body(summary, payload, turns)))
    digest = sha256_file(raw_path)
    rel_path = raw_path.relative_to(ROOT).as_posix()
    previous = manifest_map.get(rel_path)
    upsert_manifest(
        {
            "raw_path": rel_path,
            "raw_type": "chat",
            "agent": "codex",
            "thread_id": payload["session_id"],
            "source_type": "chat-session",
            "sha256": digest,
            "updated_at": payload["session_timestamp"],
            "processed_sha": None if previous is None else previous.get("processed_sha"),
            "compiled_at": None if previous is None else previous.get("compiled_at"),
            "dirty": True if previous is None else digest != previous.get("processed_sha"),
            "summary": summary,
            "source_log": payload["source_log"],
            "source_kind": payload["source_kind"],
            "compiled_targets": [] if previous is None else previous.get("compiled_targets", []),
        }
    )
    return raw_path


def main() -> int:
    parser = argparse.ArgumentParser(description="从当前 Codex 会话日志批量导入聊天 raw。")
    parser.add_argument("--include-archived", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    logs = collect_logs(include_archived=args.include_archived)
    if args.limit > 0:
        logs = logs[: args.limit]

    manifest_map = existing_manifest_map()
    imported = 0
    for source_kind, path in logs:
        payload = parse_log(path, source_kind)
        if payload is None:
            continue
        result = import_one(payload, manifest_map)
        if result is not None:
            print(result)
            imported += 1
    print(f"imported={imported}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
