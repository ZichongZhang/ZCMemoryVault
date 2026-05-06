from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import CHAT_DIR, ROOT, load_manifest, now_iso, read_text, render_frontmatter, sha256_file, split_frontmatter, upsert_manifest, write_text


def read_arg_or_file(text: str | None, file_path: str | None) -> str:
    if text:
        return text.strip()
    if file_path:
        return Path(file_path).read_text(encoding="utf-8").strip()
    raise ValueError("必须提供文本参数或文件参数。")


def target_path(agent: str, thread_id: str) -> Path:
    now = now_iso()
    year, month, day = now[:4], now[5:7], now[8:10]
    prefix = "codex-thread" if agent == "codex" else "claude-thread"
    filename = f"{prefix}-{thread_id}.md"
    return CHAT_DIR / agent / year / month / day / filename


def next_turn_index(body: str) -> int:
    count = body.count("## Turn ")
    return count + 1


def append_turn(body: str, user_text: str, assistant_text: str, turn_index: int) -> str:
    turn_block = (
        f"\n## Turn {turn_index:04d}\n\n"
        f"### User\n\n{user_text.strip()}\n\n"
        f"### Assistant\n\n{assistant_text.strip()}\n"
    )
    if "# Dialogue" not in body:
        body = body.rstrip() + "\n\n# Dialogue\n"
    return body.rstrip() + turn_block + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="将用户问题与助手最终回答追加到聊天 raw。")
    parser.add_argument("--agent", choices=["codex", "claudecode"], required=True)
    parser.add_argument("--thread-id", required=True)
    parser.add_argument("--user")
    parser.add_argument("--assistant")
    parser.add_argument("--user-file")
    parser.add_argument("--assistant-file")
    parser.add_argument("--summary", default="")
    parser.add_argument("--tags", nargs="*", default=[])
    args = parser.parse_args()

    user_text = read_arg_or_file(args.user, args.user_file)
    assistant_text = read_arg_or_file(args.assistant, args.assistant_file)
    raw_path = target_path(args.agent, args.thread_id)

    if raw_path.exists():
        meta, body = split_frontmatter(read_text(raw_path))
    else:
        meta = {
            "type": "raw-chat",
            "agent": args.agent,
            "thread_id": args.thread_id,
            "created": now_iso(),
            "updated": now_iso(),
            "status": "new",
            "summary": args.summary,
            "tags": sorted(set(["raw", "chat"] + args.tags)),
        }
        body = "# Session Summary\n\n"
        body += (args.summary or "待补充摘要。") + "\n\n# Dialogue\n"

    turn_index = next_turn_index(body)
    body = append_turn(body, user_text, assistant_text, turn_index)
    meta["updated"] = now_iso()
    if args.summary and not str(meta.get("summary", "")).strip():
        meta["summary"] = args.summary
    existing_tags = meta.get("tags") or []
    if not isinstance(existing_tags, list):
        existing_tags = [str(existing_tags)]
    meta["tags"] = sorted(set(existing_tags + args.tags + ["raw", "chat"]))

    write_text(raw_path, render_frontmatter(meta, body))
    digest = sha256_file(raw_path)
    previous = next((entry for entry in load_manifest() if entry.get("raw_path") == raw_path.relative_to(ROOT).as_posix()), None)

    upsert_manifest(
        {
            "raw_path": raw_path.relative_to(ROOT).as_posix(),
            "raw_type": "chat",
            "agent": args.agent,
            "thread_id": args.thread_id,
            "source_type": "chat-session",
            "sha256": digest,
            "updated_at": meta["updated"],
            "processed_sha": None if previous is None else previous.get("processed_sha"),
            "compiled_at": None if previous is None else previous.get("compiled_at"),
            "dirty": True,
            "summary": meta.get("summary", ""),
            "compiled_targets": [] if previous is None else previous.get("compiled_targets", []),
        }
    )
    print(raw_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
