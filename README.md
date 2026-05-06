# MemoryVault

这是一个基于 Karpathy LLM Wiki 思路的本地外置记忆系统。

它的目标不是让 agent 每轮都自动读取整套记忆，而是：

- 默认任务优先
- 只有任务依赖用户历史、偏好、风格或连续性上下文时，才读取记忆
- 读取记忆前锁定当前任务，读取后回到当前任务
- 普通任务不自动写入 raw，只有满足写入条件时才沉淀原始记录
- 读取、写入、整理分别由脚本做硬限制、候选确认和事务锁
- 通过 `raw -> wiki -> AGENTS managed core preferences` 的分层机制维护长期协作信息

## 三层主结构

- `10-raw/`
  原始输入层，包含聊天记录、个人笔记和外部来源副本。
- `20-wiki/`
  编译后的长期记忆层，由模型维护为主。
- `30-rules/`
  唯一真相源规则层。

## 部署到 `.codex`

本仓库内已生成一份可部署的 `.codex` 模板文件，位于：

- [95-deploy/.codex/AGENTS.md](</C:/Users/Administrator/Documents/MemoryVault/95-deploy/.codex/AGENTS.md>)

如果你要让 Codex 启动时使用这套记忆系统，请手动把它放到当前用户主目录下的 `.codex`：

- `%USERPROFILE%\.codex\AGENTS.md`

注意：

- `.codex\AGENTS.md` 是唯一桥接入口
- 核心默认偏好通过 promotion 受控写入部署版 `95-deploy/.codex/AGENTS.md` 的 managed block
- 不要让模型自动清空或自动重建 `.codex` 目录

## 常用脚本

```powershell
python .\50-scripts\append_raw_chat.py --agent codex --thread-id demo --user "用户问题" --assistant "助手回答"
python .\50-scripts\import_codex_history.py --include-archived
python .\50-scripts\import_note_file.py --source D:\notes\idea.md --title "我的想法"
python .\50-scripts\sync_raw_state.py --prune-missing
python .\50-scripts\memory_read.py reset --task-anchor "当前任务"
python .\50-scripts\memory_read.py read --session-id <reset返回的session_id> --level wiki 20-wiki/index.md
python .\50-scripts\memory_capture.py list
python .\50-scripts\memory_txn.py status
python .\50-scripts\prepare_compile_queue.py report
python .\50-scripts\build_index.py
python .\50-scripts\validate_index.py
python .\50-scripts\lint_memory.py
python .\50-scripts\backfill_compiled_targets.py
```

promotion 受控回写：

```powershell
python .\50-scripts\apply_promotion.py --dry-run
```

## `prepare_compile_queue.py` 现在做什么

这个脚本现在只做两件事：

- 列出当前 `dirty raw`
- 列出这些 raw 已有的 `compiled_targets`

它**不再**做任何 `preferences / style / truths / entities / relations` 候选提取。  
真正的语义判断由模型自己阅读 raw 和已有 wiki 后完成。

## 模型整理运行协议

现在项目内已经补齐固定的整理运行协议：

- [30-rules/organize-playbook.md](</C:/Users/Administrator/Documents/MemoryVault/30-rules/organize-playbook.md>)
- [30-rules/context-budget.md](</C:/Users/Administrator/Documents/MemoryVault/30-rules/context-budget.md>)
- [40-state/compile-run-template.md](</C:/Users/Administrator/Documents/MemoryVault/40-state/compile-run-template.md>)
- [40-state/compile-register-template.md](</C:/Users/Administrator/Documents/MemoryVault/40-state/compile-register-template.md>)

也就是说，当你触发“整理记忆 / 编译笔记 / 同步记忆”时，模型不应临场发挥，而应按 playbook 固定步骤运行：

1. 先生成 compile queue
2. 逐个处理 dirty raw
3. 先更新 episodes
4. 再更新长期记忆分类
5. 更新 index
6. 登记 compiled_targets、promotion candidates、index 变更
7. 最后再 mark processed

整理时还必须遵守上下文预算：raw 原文件保持完整，但按 dirty raw 分批处理，最多 5 条一批；如果单条 raw 过长，则单独成批。

## 读取与写入边界

读取记忆时，模型必须先锁定当前用户请求作为 `task anchor`，再运行 `memory_read.py reset` 自动创建当前用户 turn 的 `read-session-id`。同一用户 turn 内所有 `memory_read.py` 调用必须使用同一个 session；下一次用户提问如果需要记忆，必须生成新的 session。标准记忆读取最多执行一轮 wiki 查找；wiki 不足时最多执行一轮 raw 证据查找。raw 读取后必须停止继续查找，转回当前任务。超预算内容可由脚本截断；看到 `truncated=true` 后，模型必须基于 task anchor 做任务相关性压缩，保留相关事实/偏好/决策/证据/待办，压缩无关历史上下文。

写入记忆不再是每轮自动行为。只有用户明确要求写入、出现稳定偏好/长期事实/重要项目决策、连续协作很长并得到用户同意，或用户触发整理记忆时，才进入 `memory_capture.py` 候选/确认流程。写入 raw 与整理 wiki 默认分开；用户明确要求“写入并整理”时才联动执行。

整理记忆必须通过 `memory_txn.py` 创建事务锁和 staging，避免中途失败后状态不可追踪。完成校验后 commit；失败时 abort。

## 手工笔记接入示例

### 方式 A：手工放入 inbox

1. 把你的笔记放到：
   - `10-raw/notes/inbox/`
2. 运行：

```powershell
python .\50-scripts\sync_raw_state.py --prune-missing
python .\50-scripts\prepare_compile_queue.py report
```

3. 然后按 `compile-memory.md` 把 dirty note 编译进 wiki

### 方式 B：显式导入

```powershell
python .\50-scripts\import_note_file.py --source D:\notes\idea.md --title "我的想法"
python .\50-scripts\prepare_compile_queue.py report
```

## 清空脚本

已提供仅供用户手动运行的清空脚本：

- [50-scripts/clear_memory_system.ps1](</C:/Users/Administrator/Documents/MemoryVault/50-scripts/clear_memory_system.ps1>)

用途：

- 清空 `10-raw/`
- 清空 `20-wiki/` 中的记忆条目
- 清空 `40-state/`
- 将系统恢复为最小空白状态

严格规则：

- 模型和 agent 绝对不可以自行运行这个脚本
- 这个脚本只能由用户手动执行
- 脚本内部要求显式确认短语后才会执行
