from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import STATE_DIR, now_iso, read_text, sha1_text, write_text

CAPTURE_CANDIDATES_PATH = STATE_DIR / "capture-candidates.jsonl"

ALLOWED_REASONS = {
    "explicit-user-request",
    "stable-preference",
    "long-term-fact",
    "important-decision",
    "stage-result",
    "long-collaboration-approved",
    "organize-trigger",
}


def text_arg(value: str | None, path: str | None) -> str:
    if value:
        return value.strip()
    if path:
        return Path(path).read_text(encoding="utf-8").strip()
    raise ValueError("必须提供文本或文件。")


def load_candidates() -> list[dict]:
    if not CAPTURE_CANDIDATES_PATH.exists():
        return []
    items: list[dict] = []
    for line in read_text(CAPTURE_CANDIDATES_PATH).splitlines():
        if line.strip():
            items.append(json.loads(line))
    return items


def save_candidates(items: list[dict]) -> None:
    text = "\n".join(json.dumps(item, ensure_ascii=False) for item in items)
    if text:
        text += "\n"
    write_text(CAPTURE_CANDIDATES_PATH, text)


def validate_reason(reason: str) -> None:
    if reason not in ALLOWED_REASONS:
        allowed = ", ".join(sorted(ALLOWED_REASONS))
        raise ValueError(f"reason 不允许: {reason}; allowed: {allowed}")


def create_candidate(args: argparse.Namespace) -> int:
    validate_reason(args.reason)
    user_text = text_arg(args.user, args.user_file)
    assistant_text = text_arg(args.assistant, args.assistant_file)
    candidate_id = sha1_text("|".join([args.agent, args.thread_id, args.reason, user_text, assistant_text]))[:12]
    items = load_candidates()
    if any(item.get("id") == candidate_id for item in items):
        print(candidate_id)
        return 0
    items.append(
        {
            "id": candidate_id,
            "created_at": now_iso(),
            "status": "candidate",
            "agent": args.agent,
            "thread_id": args.thread_id,
            "reason": args.reason,
            "summary": args.summary,
            "user": user_text,
            "assistant": assistant_text,
            "approved": False,
            "raw_path": "",
        }
    )
    save_candidates(items)
    print(candidate_id)
    return 0


def list_candidates() -> int:
    items = load_candidates()
    pending = [item for item in items if item.get("status") == "candidate"]
    print(json.dumps(pending, ensure_ascii=False, indent=2))
    return 0


def approve_candidate(candidate_id: str) -> int:
    items = load_candidates()
    for item in items:
        if item.get("id") != candidate_id:
            continue
        if item.get("status") == "written":
            print(item.get("raw_path", ""))
            return 0
        command = [
            sys.executable,
            str(SCRIPT_DIR / "append_raw_chat.py"),
            "--agent",
            item["agent"],
            "--thread-id",
            item["thread_id"],
            "--user",
            item["user"],
            "--assistant",
            item["assistant"],
            "--summary",
            item.get("summary", ""),
        ]
        result = subprocess.run(command, cwd=str(SCRIPT_DIR.parent), text=True, capture_output=True, check=True)
        raw_path = result.stdout.strip()
        item["status"] = "written"
        item["approved"] = True
        item["approved_at"] = now_iso()
        item["raw_path"] = raw_path
        save_candidates(items)
        print(raw_path)
        return 0
    raise ValueError(f"找不到 capture candidate: {candidate_id}")


def reject_candidate(candidate_id: str) -> int:
    items = load_candidates()
    for item in items:
        if item.get("id") == candidate_id:
            item["status"] = "rejected"
            item["rejected_at"] = now_iso()
            item["user_sha1"] = sha1_text(str(item.get("user", "")))
            item["assistant_sha1"] = sha1_text(str(item.get("assistant", "")))
            item["user"] = ""
            item["assistant"] = ""
            save_candidates(items)
            print(candidate_id)
            return 0
    raise ValueError(f"找不到 capture candidate: {candidate_id}")


def main() -> int:
    parser = argparse.ArgumentParser(description="创建、确认或拒绝 chat raw 写入候选。")
    sub = parser.add_subparsers(dest="command", required=True)

    candidate = sub.add_parser("candidate")
    candidate.add_argument("--agent", choices=["codex", "claudecode"], required=True)
    candidate.add_argument("--thread-id", required=True)
    candidate.add_argument("--reason", required=True)
    candidate.add_argument("--user")
    candidate.add_argument("--assistant")
    candidate.add_argument("--user-file")
    candidate.add_argument("--assistant-file")
    candidate.add_argument("--summary", default="")

    sub.add_parser("list")

    approve = sub.add_parser("approve")
    approve.add_argument("--id", required=True)

    reject = sub.add_parser("reject")
    reject.add_argument("--id", required=True)

    args = parser.parse_args()
    if args.command == "candidate":
        return create_candidate(args)
    if args.command == "list":
        return list_candidates()
    if args.command == "approve":
        return approve_candidate(args.id)
    if args.command == "reject":
        return reject_candidate(args.id)
    raise RuntimeError(args.command)


if __name__ == "__main__":
    raise SystemExit(main())
