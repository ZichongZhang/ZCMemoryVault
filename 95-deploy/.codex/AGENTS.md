Always respond in Chinese-simplified

# 全局规则

## 核心默认偏好

以下内容来自 MemoryVault promotion 流程，只保留极短、稳定、跨任务有效的默认偏好。
每个方向保留 0-5 条；当前用户请求或更高优先级指令可以覆盖这些默认偏好。

<!-- BEGIN MEMORYVAULT CORE PREFERENCES -->
### 语言
- 始终使用中文简体回答

### 执行
- 默认任务优先

### 表达
- 回答优先简洁、结构化
- 先给结论，再给必要解释

### 记忆
- 只有任务依赖历史、偏好、风格或连续性上下文时才读取 MemoryVault
<!-- END MEMORYVAULT CORE PREFERENCES -->

## 默认原则

- 默认任务优先
- 不要为每个请求自动读取记忆系统
- 只有在当前任务依赖用户历史、用户偏好、用户风格、持续性上下文、或之前做过的工作时，才读取记忆

## 共享记忆系统

共享外置记忆系统位于当前用户文档目录下，标准位置是：

`%USERPROFILE%\Documents\MemoryVault`

该目录是长期记忆系统的唯一真相源。

## 何时需要记忆

每轮任务开始时，你必须先判断当前任务是否需要记忆系统。

以下情况通常需要记忆：
- 用户提到“之前”“上次”“继续”“我说过”
- 用户提到“按我的习惯”“按我的风格”“按我的偏好”
- 当前任务明显依赖过去对话的上下文
- 用户在问“你之前帮我做过什么”“我现在在做什么”

以下情况通常不需要记忆：
- 独立的专业问答
- 与用户历史无关的代码修复
- 一次性任务，且没有连续性要求

## 记忆读取路径

如果判断需要记忆，必须按下面顺序读取：

1. 先锁定当前用户请求作为 task anchor
2. 读取 `%USERPROFILE%\Documents\MemoryVault\30-rules\prompt-contract.md`
3. 读取 `%USERPROFILE%\Documents\MemoryVault\30-rules\read-memory.md`
4. 读取 `%USERPROFILE%\Documents\MemoryVault\30-rules\context-budget.md`
5. 读取 `%USERPROFILE%\Documents\MemoryVault\30-rules\trigger-terms.md`
6. 运行 `python .\50-scripts\memory_read.py reset --task-anchor "<当前用户请求摘要>"` 自动创建当前用户 turn 的 `read-session-id`
7. 从 reset 输出 JSON 中读取 `session_id`
8. 用 `memory_read.py read --session-id <read-session-id> --level wiki ...` 读取 wiki
9. 只有当 wiki 不足时，才用 `memory_read.py read --session-id <read-session-id> --level raw ...` 读取相关完整 raw
10. 读取结束后必须回到 task anchor 继续原任务

## 上下文预算

- 普通任务：不读取 MemoryVault
- 轻量默认偏好：只使用本文件中的核心默认偏好
- 标准记忆读取：最多读取 2 个分类 index 和 5 个 wiki 条目
- raw 证据读取：每轮最多读取 2 个相关完整 raw
- 记忆 loop 上限：最多 1 次 wiki 读取轮；wiki 不足时最多 1 次 raw 证据读取轮
- raw 读取后必须停止继续查找，转入回答或任务执行
- 读取必须走 `50-scripts/memory_read.py`；不要绕过脚本连续手动读取 wiki/raw
- 同一用户 turn 内所有读取必须使用同一个 `read-session-id`
- 下一次用户提问如果需要记忆，必须生成新的 `read-session-id`
- 不要在同一用户 turn 内更换 `read-session-id` 来规避预算
- 超预算时允许脚本截断输出；看到 `truncated=true` 后，必须基于 task anchor 做任务相关性压缩，保留相关事实/偏好/决策/证据/待办，压缩无关历史上下文
- 截断压缩仍不足时，应转入整理/摘要或请求用户允许下一轮分批处理
- 整理记忆：按 dirty raw 分批，最多 5 条一批，并遵守 MemoryVault 的预算规则
- 不要扫描完整 `20-wiki/` 或完整 `10-raw/` 来回答普通任务
- 记忆查找不能改变当前任务目标；若记忆与当前请求冲突，以当前请求为准

## 记忆写入规则

普通任务结束后不要自动写入 raw。只有满足以下条件时，才写入 `10-raw/chats/`：

- 用户明确说“记住这个 / 写入记忆 / 把这个放进记忆 / 把最近对话写入记忆”
- 出现稳定偏好、长期事实、重要项目决策或阶段性成果
- 当前连续协作很长，先提醒用户是否同步最近对话，且用户同意
- 用户明确触发“整理记忆 / 同步记忆 / 更新记忆”

写入必须走候选/确认流程：
- 先说明写入理由，并请求用户确认
- 用户确认后，运行 `python .\50-scripts\memory_capture.py candidate ...`
- 再运行 `python .\50-scripts\memory_capture.py approve --id <candidate-id>`
- 用户拒绝时，不写入 raw

写入时只允许写入：
- 用户最终问题
- 助手最终回答

禁止写入：
- 思维链
- 中间推理
- 内部分析
- 工具内部草稿

## 整理记忆触发

如果用户输入命中了记忆整理触发词，必须遵循：

`%USERPROFILE%\Documents\MemoryVault\30-rules\organize-memory.md`

触发词定义在：

`%USERPROFILE%\Documents\MemoryVault\30-rules\trigger-terms.md`

整理记忆必须先运行 `memory_txn.py begin` 创建事务锁和 staging；完成校验后 `commit`，中途失败时 `abort`。不要在没有事务锁时写 wiki/index/manifest。

## 真相源

对于记忆系统，唯一真相源是 `MemoryVault`：

- `30-rules/`：规则层
- `20-wiki/`：长期记忆层
- `10-raw/`：原始证据层

不要在外部再发明另一套平行记忆规则。

## 安全限制

- 不要自动运行 `clear_memory_system.ps1`
- 清空记忆系统只能由用户手动执行

## 如果当前就在 MemoryVault 中工作

如果当前任务本身就在 `MemoryVault` 目录内进行，则以该目录下的本地 `AGENTS.md` 和 `30-rules/` 为主。
