from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import INDEX_VALIDATION_PATH, WIKI_DIR, load_checkpoints, now_iso, parse_markdown_links, read_text, save_checkpoints, write_text

CATEGORY_DIRS = ["profile", "preferences", "style", "truths", "entities", "relations", "episodes"]


def load_index_text(path: Path) -> str:
    return read_text(path) if path.exists() else ""


def index_mentions(path: Path, index_text: str) -> bool:
    rel = path.relative_to(WIKI_DIR).with_suffix("").as_posix()
    links = parse_markdown_links(index_text)
    same_folder_target = path.with_suffix("").name
    return rel in links or same_folder_target in links


def main() -> int:
    root_index = load_index_text(WIKI_DIR / "index.md")
    lines = [
        "---",
        "type: index-validation",
        f'updated: "{now_iso()}"',
        "graph-excluded: true",
        "---",
        "# Index Validation",
        "",
    ]

    for category in CATEGORY_DIRS:
        category_index_path = WIKI_DIR / category / "index.md"
        category_index = load_index_text(category_index_path)
        lines.append(f"## {category}")
        if not category_index:
            lines.append(f"- 缺少分类索引：`20-wiki/{category}/index.md`")
            lines.append("")
            continue
        if category not in parse_markdown_links(root_index) and f"{category}/index" not in root_index:
            lines.append(f"- 根索引可能未链接到 `{category}/index.md`")
        items = [path for path in (WIKI_DIR / category).glob("*.md") if path.name != "index.md"]
        if not items:
            lines.append("- 当前没有条目")
            lines.append("")
            continue
        missing = [path for path in items if not index_mentions(path, category_index)]
        if missing:
            for path in missing:
                lines.append(f"- 分类索引未收录：`{path.relative_to(WIKI_DIR).as_posix()}`")
        else:
            lines.append("- 分类索引收录完整")
        lines.append("")

    write_text(INDEX_VALIDATION_PATH, "\n".join(lines).rstrip() + "\n")
    checkpoints = load_checkpoints()
    checkpoints["last_index_validation"] = now_iso()
    save_checkpoints(checkpoints)
    print(INDEX_VALIDATION_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
