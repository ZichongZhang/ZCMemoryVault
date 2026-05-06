from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import CAPTURE_CANDIDATES_PATH, CATALOG_PATH, MANIFEST_PATH, PROMOTION_CANDIDATES_PATH, ROOT, WIKI_DIR, read_text, split_frontmatter

REQUIRED_FILES = [
    ROOT / "README.md",
    ROOT / "AGENTS.md",
    ROOT / "CLAUDE.md",
    ROOT / "30-rules" / "system.md",
    ROOT / "30-rules" / "prompt-contract.md",
    ROOT / "30-rules" / "read-memory.md",
    ROOT / "30-rules" / "context-budget.md",
    ROOT / "30-rules" / "capture-chat.md",
    ROOT / "30-rules" / "ingest-notes.md",
    ROOT / "30-rules" / "compile-memory.md",
    ROOT / "30-rules" / "organize-playbook.md",
    ROOT / "30-rules" / "index-maintenance.md",
    ROOT / "30-rules" / "conflict.md",
    ROOT / "30-rules" / "trigger-terms.md",
    ROOT / "30-rules" / "promotion.md",
    ROOT / "40-state" / "compile-run-template.md",
    ROOT / "40-state" / "compile-register-template.md",
    ROOT / "50-scripts" / "append_raw_chat.py",
    ROOT / "50-scripts" / "memory_read.py",
    ROOT / "50-scripts" / "memory_capture.py",
    ROOT / "50-scripts" / "memory_txn.py",
    ROOT / "50-scripts" / "import_codex_history.py",
    ROOT / "50-scripts" / "import_note_file.py",
    ROOT / "50-scripts" / "sync_raw_state.py",
    ROOT / "50-scripts" / "prepare_compile_queue.py",
    ROOT / "50-scripts" / "backfill_compiled_targets.py",
    ROOT / "50-scripts" / "validate_index.py",
    ROOT / "50-scripts" / "lint_memory.py",
    ROOT / "50-scripts" / "apply_promotion.py",
    ROOT / "50-scripts" / "clear_memory_system.ps1",
]


def check_required() -> list[str]:
    issues = []
    for path in REQUIRED_FILES:
        if not path.exists():
            issues.append(f"缺失文件: {path.relative_to(ROOT).as_posix()}")
    return issues


def check_jsonl(path: Path, label: str) -> list[str]:
    issues = []
    if not path.exists():
        return issues
    for index, line in enumerate(read_text(path).splitlines(), start=1):
        if not line.strip():
            continue
        try:
            json.loads(line)
        except json.JSONDecodeError as exc:
            issues.append(f"{label} 第 {index} 行 JSON 无效: {exc}")
    return issues


def check_wiki_frontmatter() -> list[str]:
    issues = []
    for path in WIKI_DIR.rglob("*.md"):
        meta, _body = split_frontmatter(read_text(path))
        if not meta:
            issues.append(f"缺少 frontmatter: {path.relative_to(ROOT).as_posix()}")
            continue
        if "type" not in meta:
            issues.append(f"缺少 type: {path.relative_to(ROOT).as_posix()}")
        if "updated" not in meta:
            issues.append(f"缺少 updated: {path.relative_to(ROOT).as_posix()}")
    return issues


def main() -> int:
    issues = []
    issues.extend(check_required())
    issues.extend(check_jsonl(MANIFEST_PATH, "manifest.jsonl"))
    issues.extend(check_jsonl(PROMOTION_CANDIDATES_PATH, "promotion-candidates.jsonl"))
    issues.extend(check_jsonl(CAPTURE_CANDIDATES_PATH, "capture-candidates.jsonl"))
    issues.extend(check_wiki_frontmatter())
    if not CATALOG_PATH.exists():
        issues.append("缺少 20-wiki/_catalog.json，请先运行 build_index.py")
    if issues:
        print("Memory lint 发现以下问题：")
        for issue in issues:
            print(f"- {issue}")
        return 1
    print("Memory lint 通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
