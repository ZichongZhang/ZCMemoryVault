# Read Memory Rules

## 何时需要记忆

当任务依赖以下任一类信息时，才读取记忆：

- 用户历史
- 用户偏好
- 用户风格
- 之前做过的工作
- 持续性上下文

典型触发信号：

- `之前`
- `上次`
- `继续`
- `按我的习惯`
- `按我的风格`
- `我说过`
- `你之前帮我做过`

## 何时不需要记忆

- 独立技术问答
- 与用户历史无关的代码修复
- 一次性生成任务
- 当前请求未涉及历史或个性化要求

## 主读取路径

1. 先锁定当前用户请求，形成 task anchor。
2. 运行 `python .\50-scripts\memory_read.py reset --task-anchor "<当前用户请求摘要>"` 自动创建当前用户 turn 的 `read-session-id`。
3. 从 reset 输出 JSON 中读取 `session_id`。
4. 用 `memory_read.py read --session-id <read-session-id> --level wiki ...` 读取 `20-wiki/index.md`、最多 2 个相关分类 `index.md`、最多 5 个具体条目
5. 仅当 wiki 不足时，用 `memory_read.py read --session-id <read-session-id> --level raw ...` 回看最多 2 个相关完整 raw
6. 不绕过 `memory_read.py` 手动扩大读取范围
7. 读取结束后必须回到 task anchor，继续执行原任务

## Read Session

- 一个 read session 对应一个用户 turn。
- 一个用户 turn = 用户一次提问 + 模型给出最终回答前的全部 agent loop。
- 同一用户 turn 内所有 `memory_read.py` 调用必须使用同一个 `read-session-id`。
- 下一次用户提问如果需要记忆，必须生成新的 `read-session-id`。
- 默认由 `memory_read.py reset` 自动生成 `read-session-id` 并返回。
- 用户不需要手动提供 `read-session-id`。
- 如果外部系统能提供稳定 turn id，也可以显式传入 `--session-id <agent>-<thread-id>-turn-<turn-no>`。

## Task Anchor

- 记忆查找不能改变当前任务目标。
- 读取记忆前，先保留当前用户请求作为 task anchor。
- 读取记忆后，只提取与 task anchor 直接相关的信息。
- 如果记忆内容与当前用户请求冲突，以当前用户请求为准。
- 记忆不足时，说明缺口，不继续扩展查找范围。

## Loop 上限

- 需要记忆时，最多执行 1 次 wiki 读取轮。
- wiki 不足时，最多执行 1 次 raw 证据读取轮。
- raw 读取后必须停止继续查找，转入回答或任务执行。
- 不因为好奇或泛化联想继续打开更多 wiki/raw。
- loop 上限由 `40-state/read-sessions/<read-session-id>.json` 记录，并由 `memory_read.py` 拒绝超限读取。

## 预算

- 读取等级和 token 预算以 `30-rules/context-budget.md` 为准。
- raw 保持完整，不为了节省上下文切分原文件。
- 当读取内容超预算时，`memory_read.py` 可输出截断文本并标记 truncated。
- 看到 truncated 后，必须基于 task anchor 做任务相关性压缩：保留与当前任务直接相关的事实、偏好、决策、证据和待办，压缩或忽略无关历史、寒暄、重复过程、旧上下文和低相关细节。
- 截断压缩后仍不足时，优先整理/压缩为 episode 摘要，或向用户说明需要下一轮分批继续。
