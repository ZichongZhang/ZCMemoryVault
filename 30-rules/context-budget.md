# Context Budget Rules

## 目标

控制 MemoryVault 接入 Codex 后的额外 token、工具调用和 agent loop 成本。

## 工具硬限制

- 读取 MemoryVault 时必须优先使用 `50-scripts/memory_read.py`。
- 该脚本以 `read-session-id` 记录当前用户 turn 的读取状态、限制 wiki/raw loop 次数、限制文件数量，并在超预算时截断输出。
- 每个用户 turn 必须使用唯一 `read-session-id`；默认由 `memory_read.py reset` 自动生成并返回。
- 同一 turn 内不得更换 session-id 来规避预算。
- 禁止绕过脚本连续手动读取多个 wiki/raw 文件来规避预算。

## 读取等级

### L0：无记忆

- 适用：独立问答、一次性任务、与历史无关的代码修复。
- 行为：不读取 MemoryVault。
- 目标额外成本：0。

### L1：核心默认偏好

- 适用：只需要语言、回答风格、任务优先等稳定默认偏好。
- 行为：使用部署版 `AGENTS.md` 中的 managed core preferences。
- 目标额外成本：不额外发起文件读取。

### L2：Wiki 记忆

- 适用：任务依赖用户历史、偏好、风格、之前工作或持续上下文。
- 行为：读取 `20-wiki/index.md`，再读取最多 2 个相关分类 index，最后读取最多 5 个具体 wiki 条目。
- Loop 上限：最多 1 次 wiki 读取轮。
- 目标额外成本：尽量控制在 15k tokens 内。

### L3：Raw 证据

- 适用：wiki 无法充分回答，必须回看原始证据。
- 行为：根据 wiki evidence 或 manifest 定位 raw，每轮最多读取 2 个完整 raw。
- Loop 上限：最多 1 次 raw 证据读取轮。
- 预算：优先控制在 80k tokens 内；如果单个 raw 已超过预算，则单独处理该 raw，不再继续读取其他 raw。

### L4：整理编译

- 适用：用户明确触发“整理记忆 / 更新记忆 / 同步记忆 / 编译笔记”等。
- 行为：按 `organize-playbook.md` 处理 dirty raw。
- 预算：每批最多 5 条 dirty raw，同时 raw 总量粗估不超过 120k tokens；若单个 raw 超过预算，则单独成批。

## Raw 原则

- `10-raw/` 是完整原始证据层，不因预算限制而拆分原文件。
- 降低成本应依靠 `episodes`、wiki 条目、compiled_targets 和批次控制。
- 普通记忆读取优先使用 wiki；raw 只作证据补充。

## 停止规则

- 不为普通任务扫描完整 `20-wiki/`。
- 不为普通任务扫描完整 `10-raw/`。
- 一次 wiki 读取轮和一次 raw 证据读取轮后，必须停止继续查找。
- 若仍无法确认，应说明记忆缺口并回到当前任务，不继续扩大范围。
- 当内容超过预算时，`memory_read.py` 可截取头尾并标记 truncated，同时要求模型按 task anchor 做任务相关性压缩。
- 若任务相关性压缩后仍不足，应转入整理流程生成/更新 episode 摘要，或请求用户允许下一轮分批处理，不继续扩大读取范围。
