from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import STATE_DIR, now_iso, read_text, sha1_text, write_text

RUNS_DIR = STATE_DIR / "runs"
LOCK_PATH = STATE_DIR / "memory.lock"


def read_lock() -> dict | None:
    if not LOCK_PATH.exists():
        return None
    try:
        return json.loads(read_text(LOCK_PATH))
    except json.JSONDecodeError:
        return {"run_id": "unknown", "raw": read_text(LOCK_PATH)}


def write_json(path: Path, payload: dict) -> None:
    write_text(path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def run_dir(run_id: str) -> Path:
    return RUNS_DIR / run_id


def begin(args: argparse.Namespace) -> int:
    current = read_lock()
    if current and not args.force:
        raise RuntimeError(f"已有整理事务锁: {current}")
    seed = "|".join([now_iso(), args.trigger, args.actor])
    run_id = sha1_text(seed)[:12]
    path = run_dir(run_id)
    path.mkdir(parents=True, exist_ok=False)
    payload = {
        "run_id": run_id,
        "status": "in_progress",
        "created_at": now_iso(),
        "trigger": args.trigger,
        "actor": args.actor,
        "notes": args.notes,
        "staging_dir": path.relative_to(STATE_DIR.parent).as_posix(),
        "required_outputs": [
            "compile-run.md",
            "compiled-targets-batch.jsonl",
            "index-updates.md",
            "promotion-candidates.jsonl optional",
        ],
    }
    write_json(path / "run.json", payload)
    write_text(path / "compile-run.md", "# Compile Run\n\n")
    write_text(path / "compiled-targets-batch.jsonl", "")
    write_text(path / "index-updates.md", "# Index Updates\n\n")
    write_json(LOCK_PATH, {"run_id": run_id, "created_at": payload["created_at"], "staging_dir": payload["staging_dir"]})
    print(run_id)
    return 0


def status() -> int:
    print(json.dumps({"lock": read_lock()}, ensure_ascii=False, indent=2))
    return 0


def assert_locked(run_id: str) -> Path:
    lock = read_lock()
    if not lock:
        raise RuntimeError("当前没有整理事务锁。")
    if lock.get("run_id") != run_id:
        raise RuntimeError(f"事务锁不匹配: lock={lock.get('run_id')} requested={run_id}")
    path = run_dir(run_id)
    if not path.exists():
        raise RuntimeError(f"事务 staging 不存在: {path}")
    return path


def commit(args: argparse.Namespace) -> int:
    path = assert_locked(args.run_id)
    run_path = path / "run.json"
    payload = json.loads(read_text(run_path))
    required = ["compile-run.md", "compiled-targets-batch.jsonl", "index-updates.md"]
    missing = [name for name in required if not (path / name).exists()]
    if missing:
        raise RuntimeError(f"事务输出缺失: {missing}")
    payload["status"] = "committed"
    payload["committed_at"] = now_iso()
    payload["notes"] = args.notes or payload.get("notes", "")
    write_json(run_path, payload)
    LOCK_PATH.unlink(missing_ok=True)
    print(path)
    return 0


def abort(args: argparse.Namespace) -> int:
    path = assert_locked(args.run_id)
    run_path = path / "run.json"
    payload = json.loads(read_text(run_path)) if run_path.exists() else {"run_id": args.run_id}
    payload["status"] = "aborted"
    payload["aborted_at"] = now_iso()
    payload["reason"] = args.reason
    write_json(run_path, payload)
    LOCK_PATH.unlink(missing_ok=True)
    print(path)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="MemoryVault 整理事务锁与 staging 管理。")
    sub = parser.add_subparsers(dest="command", required=True)

    begin_parser = sub.add_parser("begin")
    begin_parser.add_argument("--trigger", required=True)
    begin_parser.add_argument("--actor", default="codex")
    begin_parser.add_argument("--notes", default="")
    begin_parser.add_argument("--force", action="store_true")

    sub.add_parser("status")

    commit_parser = sub.add_parser("commit")
    commit_parser.add_argument("--run-id", required=True)
    commit_parser.add_argument("--notes", default="")

    abort_parser = sub.add_parser("abort")
    abort_parser.add_argument("--run-id", required=True)
    abort_parser.add_argument("--reason", default="")

    args = parser.parse_args()
    if args.command == "begin":
        return begin(args)
    if args.command == "status":
        return status()
    if args.command == "commit":
        return commit(args)
    if args.command == "abort":
        return abort(args)
    raise RuntimeError(args.command)


if __name__ == "__main__":
    raise SystemExit(main())
