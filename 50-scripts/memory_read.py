from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import RAW_DIR, ROOT, READ_SESSIONS_DIR, WIKI_DIR, now_iso, read_text, sha1_text, write_text

SESSION_ID_ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")

TOKEN_TO_CHAR_RATIO = 2
WIKI_TOKEN_BUDGET = 15_000
RAW_TOKEN_BUDGET = 80_000
MAX_CATEGORY_INDEXES = 2
MAX_WIKI_ITEMS = 5
MAX_RAW_ITEMS = 2


def estimate_tokens(text: str) -> int:
    return max(1, (len(text) + TOKEN_TO_CHAR_RATIO - 1) // TOKEN_TO_CHAR_RATIO)


def token_to_chars(tokens: int) -> int:
    return max(1, tokens * TOKEN_TO_CHAR_RATIO)


def validate_session_id(session_id: str) -> str:
    value = session_id.strip()
    if not value:
        raise ValueError("session-id 不能为空。")
    if any(char not in SESSION_ID_ALLOWED for char in value):
        raise ValueError("session-id 只能包含字母、数字、横线、下划线和点。")
    if len(value) > 120:
        raise ValueError("session-id 过长。")
    return value


def auto_session_id(agent: str, task_anchor: str) -> str:
    timestamp = re.sub(r"[^0-9T]", "", now_iso())[:15]
    digest = sha1_text(task_anchor)[:8]
    return validate_session_id(f"{agent}-auto-{timestamp}-{digest}")


def session_path(session_id: str) -> Path:
    return READ_SESSIONS_DIR / f"{validate_session_id(session_id)}.json"


def default_session(session_id: str, task_anchor: str = "") -> dict:
    return {
        "session_id": validate_session_id(session_id),
        "created_at": now_iso(),
        "task_anchor": task_anchor,
        "wiki_loop_used": False,
        "raw_loop_used": False,
        "wiki_files": [],
        "raw_files": [],
        "estimated_tokens": 0,
    }


def load_session(session_id: str) -> dict:
    path = session_path(session_id)
    if not path.exists():
        raise FileNotFoundError(f"read session 不存在，请先 reset: {path}")
    return json.loads(read_text(path))


def save_session(session: dict) -> None:
    write_text(session_path(str(session["session_id"])), json.dumps(session, ensure_ascii=False, indent=2) + "\n")


def resolve_memory_path(raw_path: str) -> Path:
    value = raw_path.strip().replace("\\", "/")
    if value.startswith("./"):
        value = value[2:]
    path = Path(value)
    if path.is_absolute():
        resolved = path.resolve()
    else:
        resolved = (ROOT / path).resolve()
    root = ROOT.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"路径不在 MemoryVault 内: {raw_path}") from exc
    if not resolved.exists() or not resolved.is_file():
        raise FileNotFoundError(f"文件不存在: {raw_path}")
    return resolved


def classify_path(path: Path) -> str:
    try:
        rel_wiki = path.resolve().relative_to(WIKI_DIR.resolve())
        if rel_wiki.name == "index.md":
            return "wiki-index"
        return "wiki-item"
    except ValueError:
        pass
    try:
        path.resolve().relative_to(RAW_DIR.resolve())
        return "raw"
    except ValueError as exc:
        raise ValueError(f"只允许读取 20-wiki 或 10-raw: {path}") from exc


def remaining_budget(session: dict, level: str) -> int:
    budget = WIKI_TOKEN_BUDGET if level.startswith("wiki") else RAW_TOKEN_BUDGET
    return max(0, budget - int(session.get("estimated_tokens", 0)))


def ensure_allowed(session: dict, level: str, paths: list[Path]) -> None:
    classes = [classify_path(path) for path in paths]
    if level == "wiki":
        if session.get("wiki_loop_used"):
            raise RuntimeError("本轮已使用 wiki 读取轮，拒绝继续读取 wiki。")
        category_indexes = [path for path, kind in zip(paths, classes) if kind == "wiki-index" and path.name == "index.md" and path != WIKI_DIR / "index.md"]
        wiki_items = [path for path, kind in zip(paths, classes) if kind == "wiki-item"]
        if len(category_indexes) > MAX_CATEGORY_INDEXES:
            raise RuntimeError(f"分类 index 超限: {len(category_indexes)} > {MAX_CATEGORY_INDEXES}")
        if len(wiki_items) > MAX_WIKI_ITEMS:
            raise RuntimeError(f"wiki 条目超限: {len(wiki_items)} > {MAX_WIKI_ITEMS}")
        if any(kind == "raw" for kind in classes):
            raise RuntimeError("wiki 读取轮不能读取 raw。")
    elif level == "raw":
        if not session.get("wiki_loop_used"):
            raise RuntimeError("raw 证据读取必须发生在 wiki 读取轮之后。")
        if session.get("raw_loop_used"):
            raise RuntimeError("本轮已使用 raw 证据读取轮，拒绝继续读取 raw。")
        if any(kind != "raw" for kind in classes):
            raise RuntimeError("raw 读取轮只能读取 10-raw 文件。")
        if len(paths) > MAX_RAW_ITEMS:
            raise RuntimeError(f"raw 文件数量超限: {len(paths)} > {MAX_RAW_ITEMS}")
    else:
        raise RuntimeError(f"未知读取等级: {level}")


def render_file(path: Path, budget_tokens: int) -> tuple[str, int, bool]:
    text = read_text(path)
    tokens = estimate_tokens(text)
    if tokens <= budget_tokens:
        return text, tokens, False
    allowed_chars = token_to_chars(budget_tokens)
    head = allowed_chars // 2
    tail = allowed_chars - head
    truncated = (
        text[:head].rstrip()
        + "\n\n[MemoryVault: 内容因预算限制被截断，中间部分省略。请基于 task_anchor 做任务相关性压缩：保留与当前任务直接相关的事实、偏好、决策、证据和待办；压缩或忽略无关历史寒暄、重复过程、旧上下文和低相关细节。若仍不足，请转入整理流程生成/更新 episode 摘要，或请求用户允许下一轮分批读取。]\n\n"
        + text[-tail:].lstrip()
    )
    return truncated, estimate_tokens(truncated), True


def run_reset(session_id: str | None, task_anchor: str, agent: str) -> int:
    READ_SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    if not session_id or session_id == "auto":
        session_id = auto_session_id(agent, task_anchor)
    session = default_session(session_id, task_anchor)
    save_session(session)
    print(json.dumps({"session_id": session_id, "path": str(session_path(session_id))}, ensure_ascii=False))
    return 0


def run_status(session_id: str) -> int:
    print(json.dumps(load_session(session_id), ensure_ascii=False, indent=2))
    return 0


def run_read(session_id: str, level: str, raw_paths: list[str]) -> int:
    session = load_session(session_id)
    paths = [resolve_memory_path(item) for item in raw_paths]
    ensure_allowed(session, level, paths)
    outputs: list[str] = []
    truncated_any = False
    for path in paths:
        rel = path.relative_to(ROOT).as_posix()
        budget = remaining_budget(session, level)
        if budget <= 0:
            raise RuntimeError("读取预算已耗尽，拒绝继续读取。")
        content, tokens, truncated = render_file(path, budget)
        truncated_any = truncated_any or truncated
        session["estimated_tokens"] = int(session.get("estimated_tokens", 0)) + tokens
        if level == "wiki":
            session["wiki_files"].append(rel)
        else:
            session["raw_files"].append(rel)
        outputs.append(f"\n--- FILE: {rel} | estimated_tokens={tokens} | truncated={str(truncated).lower()} ---\n{content.rstrip()}\n")
    if level == "wiki":
        session["wiki_loop_used"] = True
    else:
        session["raw_loop_used"] = True
    session["updated_at"] = now_iso()
    save_session(session)
    if truncated_any:
        outputs.append("\n[MemoryVault: 本次读取发生截断。若需要完整语义，请转入整理流程并生成/更新 episode 摘要。]\n")
    print("\n".join(outputs).strip())
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="受控读取 MemoryVault，并执行 wiki/raw loop 与预算硬限制。")
    sub = parser.add_subparsers(dest="command", required=True)

    reset = sub.add_parser("reset")
    reset.add_argument("--session-id", default="auto")
    reset.add_argument("--task-anchor", required=True)
    reset.add_argument("--agent", default="codex")

    status = sub.add_parser("status")
    status.add_argument("--session-id", required=True)

    read = sub.add_parser("read")
    read.add_argument("--session-id", required=True)
    read.add_argument("--level", choices=["wiki", "raw"], required=True)
    read.add_argument("paths", nargs="+")

    args = parser.parse_args()
    if args.command == "reset":
        return run_reset(args.session_id, args.task_anchor, args.agent)
    if args.command == "status":
        return run_status(args.session_id)
    if args.command == "read":
        return run_read(args.session_id, args.level, args.paths)
    raise RuntimeError(args.command)


if __name__ == "__main__":
    raise SystemExit(main())
