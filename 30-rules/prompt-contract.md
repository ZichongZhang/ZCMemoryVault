# Prompt Contract

以下规则是 MemoryVault 相关任务的硬约束。

## MUST

- MUST 在每轮开始时判断是否需要记忆系统
- MUST 默认任务优先
- MUST 在读取记忆前锁定当前用户请求作为 task anchor
- MUST 为每个需要记忆的用户 turn 创建唯一 read-session-id
- MUST 在需要记忆时先读 `20-wiki/index.md`
- MUST 只读取最少量相关分类和条目
- MUST 遵守 `30-rules/context-budget.md` 的读取等级和预算
- MUST 使用 `50-scripts/memory_read.py` 执行受控记忆读取
- MUST 在 wiki 不足时才回 raw
- MUST 读取记忆后回到 task anchor 继续原任务
- MUST 仅在满足 `capture-chat.md` 写入条件并获得用户确认后，使用 `memory_capture.py` 写入 chat raw
- MUST 用 `memory_txn.py` 管理整理记忆事务锁和 staging
- MUST 通过 `manifest.jsonl` 判断 dirty
- MUST 在整理后判断是否存在可 promotion 到部署版 `AGENTS.md` managed block 的核心稳定偏好

## MUST NOT

- MUST NOT 为每个请求默认扫描整套 MemoryVault
- MUST NOT 让记忆查找改变当前任务目标
- MUST NOT 跳过 `20-wiki/index.md`
- MUST NOT 连续扩大 wiki/raw 查找范围
- MUST NOT 在普通任务结束后自动写入 raw
- MUST NOT 绕过 `memory_read.py` 规避读取预算
- MUST NOT 在同一用户 turn 内更换 read-session-id 规避预算
- MUST NOT 绕过 `memory_capture.py` 直接写入 chat raw
- MUST NOT 在没有事务锁时执行整理记忆写操作
- MUST NOT 用脚本直接重写 Markdown 索引页
- MUST NOT 向 raw / wiki 写入思维链
- MUST NOT 把一次性上下文直接提升为核心默认偏好
- MUST NOT 为核心默认偏好额外读取 `core-user-defaults.md`
- MUST NOT 运行 `50-scripts/clear_memory_system.ps1`，除非用户明确要求并由用户手动执行
