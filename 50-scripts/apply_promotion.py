from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import PROMOTION_CANDIDATES_PATH, default_agents_target, managed_block_replace, now_iso, read_text, write_text

START_MARKER = "<!-- BEGIN MEMORYVAULT CORE PREFERENCES -->"
END_MARKER = "<!-- END MEMORYVAULT CORE PREFERENCES -->"
LOG_PATH = Path(__file__).resolve().parents[1] / "40-state" / "promotion-apply-log.jsonl"
CATEGORY_TITLES = {
    "language": "语言",
    "execution": "执行",
    "style": "表达",
    "memory": "记忆",
    "output": "输出",
}


def load_candidates(path: Path) -> list[dict]:
    items = []
    if not path.exists():
        return items
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return items


def normalize_candidate(text: str) -> str:
    text = re.sub(r"\s+", " ", text.strip())
    text = text.rstrip("。.;；")
    return text


def allowed(candidate: dict, require_approved: bool, min_confidence: str) -> tuple[bool, str]:
    if require_approved and candidate.get("approved") is not True:
        return False, "not-approved"
    if candidate.get("stable") is not True:
        return False, "not-stable"
    confidence = str(candidate.get("confidence", "")).lower()
    if min_confidence == "high" and confidence not in {"high", "candidate-high"}:
        return False, "low-confidence"
    text = normalize_candidate(str(candidate.get("candidate_text", "")))
    if not text:
        return False, "empty-text"
    if "\n" in text or len(text) > 100:
        return False, "too-long"
    blocked = ["当前", "这次", "本次", "项目进度", "今天", "文件路径", "链表题", "任务状态"]
    if any(token in text for token in blocked):
        return False, "contextual-not-stable"
    return True, ""


def category_title(category: str) -> str:
    category = category.strip().lower() or "other"
    return CATEGORY_TITLES.get(category, category)


def extract_existing(text: str) -> dict[str, list[str]]:
    match = re.search(re.escape(START_MARKER) + r"(.*?)" + re.escape(END_MARKER), text, flags=re.S)
    if not match:
        return {}
    groups: dict[str, list[str]] = {}
    current = "未分类"
    for line in match.group(1).splitlines():
        stripped = line.strip()
        if stripped.startswith("### "):
            current = stripped[4:].strip()
            groups.setdefault(current, [])
        elif stripped.startswith("- "):
            groups.setdefault(current, [])
            groups[current].append(stripped[2:].strip())
    return groups


def render_grouped(groups: dict[str, list[str]], max_per_category: int) -> str:
    lines: list[str] = []
    for category, items in groups.items():
        clean_items: list[str] = []
        for item in items:
            if item and item not in clean_items:
                clean_items.append(item)
        clean_items = clean_items[:max_per_category]
        if not clean_items:
            continue
        if lines:
            lines.append("")
        lines.append(f"### {category}")
        lines.extend(f"- {item}" for item in clean_items)
    return "\n".join(lines)


def create_default_file(target: Path) -> None:
    content = (
        "Always respond in Chinese-simplified\n\n"
        "# 全局规则\n\n"
        "## 核心默认偏好\n\n"
        "以下内容来自 MemoryVault promotion 流程，只保留极短、稳定、跨任务有效的默认偏好。\n"
        "每个方向保留 0-5 条；当前用户请求或更高优先级指令可以覆盖这些默认偏好。\n\n"
        f"{START_MARKER}\n{END_MARKER}\n"
    )
    write_text(target, content)


def main() -> int:
    parser = argparse.ArgumentParser(description="将已通过筛选的 promotion 候选受控写入部署版 AGENTS.md。")
    parser.add_argument("--candidates", default=str(PROMOTION_CANDIDATES_PATH))
    parser.add_argument("--target", default=str(default_agents_target()))
    parser.add_argument("--max-items", type=int, default=20)
    parser.add_argument("--max-per-category", type=int, default=5)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--write-log", action="store_true")
    parser.add_argument("--require-approved", action="store_true")
    parser.add_argument("--min-confidence", default="high")
    args = parser.parse_args()

    candidates = load_candidates(Path(args.candidates))
    accepted: list[tuple[str, str]] = []
    skipped: list[dict[str, str]] = []
    for item in candidates:
        ok, reason = allowed(item, args.require_approved, args.min_confidence)
        text = normalize_candidate(str(item.get("candidate_text", "")))
        if ok:
            accepted.append((category_title(str(item.get("category", ""))), text))
        else:
            skipped.append({"text": text, "reason": reason})

    target = Path(args.target)
    if not target.exists():
        create_default_file(target)
    original = read_text(target)
    existing = extract_existing(original)
    merged: dict[str, list[str]] = {category: list(items) for category, items in existing.items()}
    for category, text in accepted:
        merged.setdefault(category, [])
        if text and text not in merged[category]:
            merged[category].append(text)
    limited: dict[str, list[str]] = {}
    total = 0
    for category, items in merged.items():
        limited_items = items[: args.max_per_category]
        remaining = max(args.max_items - total, 0)
        if remaining <= 0:
            break
        limited[category] = limited_items[:remaining]
        total += len(limited[category])
    block = render_grouped(limited, args.max_per_category)
    updated = managed_block_replace(original, START_MARKER, END_MARKER, block)

    if args.dry_run:
        print(updated)
    else:
        write_text(target, updated)
        print(target)

    if args.write_log:
        log_entry = {
            "applied_at": now_iso(),
            "applied": limited,
            "skipped": skipped,
        }
        with LOG_PATH.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
