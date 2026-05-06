# MemoryVault Claude Rules

## Purpose

当前目录是 MemoryVault，本目录中的规则优先于一般项目规则。

## Mandatory Reads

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

## Hard Behavior

- MUST 按需读取记忆，不默认全库扫描
- MUST 读取记忆前锁定 task anchor，读取后回到原任务
- MUST 维护 raw / wiki / state 三层分工
- MUST 仅在满足写入条件时写入 chat raw
- MUST 使用 `memory_read.py` / `memory_capture.py` / `memory_txn.py` 的工具守卫
- MUST 用规则判断是否需要 promotion，而不是直接改启动桥接文件
- MUST 只把高稳定默认偏好提升到部署版 `95-deploy/.codex/AGENTS.md` 的 managed block
- MUST NOT 将临时任务上下文提升为核心默认偏好
- MUST NOT 自行运行 `50-scripts/clear_memory_system.ps1`
