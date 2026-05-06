# Capture Chat Rules

## 目标

把用户可见聊天稳定记录到 `10-raw/chats/`。

MemoryVault 不在每轮普通对话后自动写入 raw。写入 raw 是显式或条件触发行为。

写入必须走候选/确认流程：

1. 模型判断满足写入条件时，先说明写入理由并请求用户确认。
2. 用户确认后，运行 `50-scripts/memory_capture.py candidate ...` 创建写入候选。
3. 再运行 `50-scripts/memory_capture.py approve --id <candidate-id>` 写入 raw 并更新 manifest。
4. 用户拒绝时，运行 `50-scripts/memory_capture.py reject --id <candidate-id>` 或不创建候选。

## 写入条件

满足以下任一条件时，才写入 chat raw：

- 用户明确说“记住这个 / 写入记忆 / 把这个放进记忆 / 把最近对话写入记忆”。
- 出现稳定偏好、长期事实、重要项目决策或阶段性成果。
- 当前连续协作很长，模型提醒用户是否同步最近对话，且用户同意。
- 用户明确触发“整理记忆 / 同步记忆 / 更新记忆”。

## 不写入条件

- 普通独立问答。
- 与长期偏好、历史上下文、项目状态无关的一次性任务。
- 用户只是要求执行当前任务，没有表达需要沉淀记忆。

## 允许写入

- 用户最终问题
- 助手最终回答
- 线程标识
- 时间
- 简短摘要

## 禁止写入

- 思维链
- 中间推理
- 工具内部日志
- 不可见分析

## 状态同步

写入后必须更新 `40-state/manifest.jsonl`：

- 新文件或内容变化 -> `dirty=true`
- 哈希变化作为增量编译依据

## 写入与整理

- “写入记忆”：只写 raw 并标记 dirty，不必立刻编译 wiki。
- “整理记忆”：读取 dirty raw，更新 episodes/wiki/index，并登记 compiled_targets。
- “写入并整理”：仅当用户明确要求时，先写 raw，再按整理流程编译。
