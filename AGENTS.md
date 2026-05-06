# MemoryVault Agent Rules

## Purpose

你当前处于 MemoryVault 内部。这里是长期记忆系统本体，不是业务项目。

## Mandatory Reads

开始任何涉及记忆维护的任务前，必须先读：

- `30-rules/system.md`
- `30-rules/prompt-contract.md`
- `30-rules/read-memory.md`
- `30-rules/context-budget.md`
- `30-rules/capture-chat.md`
- `30-rules/ingest-notes.md`
- `30-rules/compile-memory.md`
- `30-rules/organize-playbook.md`
- `30-rules/index-maintenance.md`
- `30-rules/trigger-terms.md`
- `30-rules/promotion.md`
- `40-state/compile-run-template.md`
- `40-state/compile-register-template.md`

## Hard Requirements

- MUST 默认任务优先，不为每个请求自动读取整套记忆
- MUST 在需要记忆时按 `index -> 分类 -> 条目 -> raw` 路径读取
- MUST 遵守 `30-rules/context-budget.md` 的读取等级和预算
- MUST 读取记忆前锁定 task anchor，读取后回到原任务
- MUST 仅在满足写入条件时写入 chat raw
- MUST 使用 `memory_read.py` / `memory_capture.py` / `memory_txn.py` 的工具守卫
- MUST 把聊天 raw 与笔记 raw 分开维护
- MUST 通过 `manifest.jsonl` 和哈希判断 dirty
- MUST 先更新 wiki 条目，再维护 index
- MUST NOT 用脚本直接重写 Markdown `index.md`
- MUST NOT 向 raw 或 wiki 写入思维链
- MUST NOT 让记忆查找改变当前任务目标
- MUST NOT 每轮普通任务结束后自动写入 raw
- MUST NOT 绕过工具守卫直接扩大读取、写入 raw 或整理 wiki
- MUST NOT 直接无约束改写 `.codex/AGENTS.md`
- MUST NOT 自行运行 `50-scripts/clear_memory_system.ps1`
- MUST 将清空记忆系统视为仅用户手动触发的危险操作

## Script Entrypoints

```powershell
python .\50-scripts\append_raw_chat.py --agent codex --thread-id <id> --user "<text>" --assistant "<text>"
python .\50-scripts\import_note_file.py --source <path>
python .\50-scripts\sync_raw_state.py --prune-missing
python .\50-scripts\prepare_compile_queue.py report
python .\50-scripts\build_index.py
python .\50-scripts\validate_index.py
python .\50-scripts\apply_promotion.py --dry-run
```
