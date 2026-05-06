# Organize Playbook

## 目标

当用户触发“整理记忆 / 编译笔记 / 同步记忆”时，模型必须按固定顺序执行，不再临场自由发挥。

## 开始前必须读取

- `30-rules/organize-memory.md`
- `30-rules/context-budget.md`
- `30-rules/compile-memory.md`
- `30-rules/index-maintenance.md`
- `30-rules/promotion.md`
- `40-state/compile-run-template.md`
- `40-state/compile-register-template.md`
- `40-state/organize-queue.md`

## 批量处理规则

### 分批策略

- `dirty raw <= 5`
  单批次处理
- `6 <= dirty raw <= 15`
  按每批 5 条处理
- `dirty raw > 15`
  先按 `raw_type` 分组，再按每批 5 条处理
- 每批同时遵守 `context-budget.md`：最多 5 条 dirty raw，且 raw 总量粗估不超过 120k tokens
- 如果单个 raw 已超过预算，该 raw 单独成批处理

### 处理顺序

1. `note` 优先于 `chat`
2. 同类型内按时间从旧到新处理

## 标准执行步骤

1. 运行 `memory_txn.py status`，确认没有其他整理事务锁
2. 运行 `memory_txn.py begin --trigger "<触发来源>"` 创建事务和 staging
3. 运行 `prepare_compile_queue.py report`
4. 读取 `organize-queue.md`
5. 基于 `compile-run-template.md` 在本轮 staging 中创建运行记录
6. 逐条打开 dirty raw；超预算 raw 单独成批，必要时先产出 episode 摘要
7. 优先读取并更新其已有 `compiled_targets`
8. 先更新或创建 `episodes`
9. 再更新 `preferences / style / truths / profile / entities / relations`
10. 更新 `20-wiki/index.md` 和分类 `index.md`
11. 基于 `compile-register-template.md` 在 staging 中登记本轮结果
12. 用 `record-compiled` 或 `record-compiled-batch` 回写 `compiled_targets`
13. 如有 promotion 候选，写入 `promotion-candidates.jsonl`
14. 运行 `validate_index.py` 和 `lint_memory.py`
15. 全部成功后运行 `memory_txn.py commit --run-id <run-id>`
16. 中途失败时运行 `memory_txn.py abort --run-id <run-id> --reason "<原因>"`

## 合并规则

- 多条 raw 若支持同一条长期记忆，应合并到同一 wiki 条目
- 仅在现有目标明显不适用时才新建条目
- 发生冲突时按 `conflict.md` 处理
