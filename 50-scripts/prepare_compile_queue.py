from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _common import (
    COMPILE_JOURNAL_PATH,
    COMPILE_QUEUE_PATH,
    load_checkpoints,
    load_manifest,
    now_iso,
    read_text,
    save_checkpoints,
    save_manifest,
    write_text,
)


def normalize_target(target: str) -> str:
    value = target.strip().replace("\\", "/")
    if value.startswith("./"):
        value = value[2:]
    return value


def render_report() -> str:
    manifest = load_manifest()
    dirty = [item for item in manifest if item.get("dirty")]
    lines = [
        "---",
        "type: compile-queue",
        f'updated: "{now_iso()}"',
        "graph-excluded: true",
        "---",
        "# Compile Queue",
        "",
        "此文件只提供结构化编译任务信息，不做任何语义候选提取。",
        "模型应自行阅读 dirty raw，并结合已有 compiled_targets 决定更新哪些 wiki 条目。",
        "",
    ]
    if not dirty:
        lines.append("- 当前没有 dirty raw。")
        return "\n".join(lines).rstrip() + "\n"

    for entry in dirty:
        lines.extend(
            [
                f"## `{entry['raw_path']}`",
                "",
                f"- 类型：`{entry.get('raw_type', '')}`",
                f"- 摘要：{entry.get('summary', '')}",
                "",
                "### 已有关联目标",
            ]
        )
        current_targets = entry.get("compiled_targets") or []
        if current_targets:
            for target in current_targets:
                lines.append(f"- `{target}`")
        else:
            lines.append("- 暂无记录")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def update_targets_for_raw(raw_path: str, targets: list[str], replace: bool, mark_processed: bool) -> None:
    manifest = load_manifest()
    changed = False
    raw_path = normalize_target(raw_path)
    targets = [normalize_target(item) for item in targets if normalize_target(item)]

    for entry in manifest:
        if entry.get("raw_path") != raw_path:
            continue
        current = [normalize_target(item) for item in (entry.get("compiled_targets") or []) if normalize_target(item)]
        merged = [] if replace else list(current)
        for target in targets:
            if target not in merged:
                merged.append(target)
        entry["compiled_targets"] = merged
        if mark_processed:
            entry["dirty"] = False
            entry["processed_sha"] = entry.get("sha256")
            entry["compiled_at"] = now_iso()
        changed = True
        break

    if not changed:
        raise ValueError(f"manifest 中找不到 raw_path: {raw_path}")
    save_manifest(manifest)


def record_compiled_batch(mapping_file: Path, replace: bool, mark_processed: bool) -> None:
    for line in mapping_file.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        payload = json.loads(line)
        update_targets_for_raw(
            payload["raw_path"],
            payload.get("compiled_targets", []),
            replace=replace,
            mark_processed=mark_processed,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="生成纯结构化 compile queue，或将模型决定的 compiled_targets 安全写回 manifest。")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("report")

    mark = sub.add_parser("mark-processed")
    mark.add_argument("--all", action="store_true")

    record = sub.add_parser("record-compiled")
    record.add_argument("--raw", required=True)
    record.add_argument("--targets", nargs="*", default=[])
    record.add_argument("--targets-file")
    record.add_argument("--replace", action="store_true")
    record.add_argument("--mark-processed", action="store_true")

    batch = sub.add_parser("record-compiled-batch")
    batch.add_argument("--mapping-file", required=True)
    batch.add_argument("--replace", action="store_true")
    batch.add_argument("--mark-processed", action="store_true")

    args = parser.parse_args()
    manifest = load_manifest()

    if args.command == "mark-processed":
        changed = False
        for entry in manifest:
            if entry.get("dirty") and args.all:
                entry["dirty"] = False
                entry["processed_sha"] = entry.get("sha256")
                entry["compiled_at"] = now_iso()
                changed = True
        if changed:
            save_manifest(manifest)
        print("ok")
        return 0

    if args.command == "record-compiled":
        targets = list(args.targets)
        if args.targets_file:
            targets.extend(Path(args.targets_file).read_text(encoding="utf-8").splitlines())
        update_targets_for_raw(args.raw, targets, replace=args.replace, mark_processed=args.mark_processed)
        print("ok")
        return 0

    if args.command == "record-compiled-batch":
        record_compiled_batch(Path(args.mapping_file), replace=args.replace, mark_processed=args.mark_processed)
        print("ok")
        return 0

    report = render_report()
    write_text(COMPILE_QUEUE_PATH, report)
    journal = read_text(COMPILE_JOURNAL_PATH) if COMPILE_JOURNAL_PATH.exists() else "# Compile Journal\n\n"
    journal += f"- {now_iso()} | 生成 compile queue | dirty={sum(1 for item in manifest if item.get('dirty'))}\n"
    write_text(COMPILE_JOURNAL_PATH, journal)
    checkpoints = load_checkpoints()
    checkpoints["last_queue_prepare"] = now_iso()
    save_checkpoints(checkpoints)
    print(COMPILE_QUEUE_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
