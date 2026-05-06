# Compile Memory Rules

## 总体思路

Memory 编译分两层：

### Stage A

`raw -> episodes`

把聊天 raw 和个人笔记 raw 编译成事件页，记录“发生了什么”。

### Stage B

`raw / episodes -> preferences / style / truths / profile / entities / relations`

从原始材料与事件页中提炼长期稳定记忆。

## 编译原则

- 先编译事件，再提炼长期记忆
- 不全库重跑，只处理 dirty 项
- 不拆分 `10-raw/` 原始会话文件；超长 raw 通过单独成批和 episode 摘要降低后续读取成本
- 整理运行必须先用 `memory_txn.py begin` 创建事务锁和 staging
- 使用 `prepare_compile_queue.py report` 生成待编译任务清单
- 模型根据 queue 更新 wiki 条目
- 模型完成编译后，必须把本次实际更新到的 wiki 页面写回 `compiled_targets`
- 全部校验和登记成功后才用 `memory_txn.py commit`
- 中途失败或无法完成时用 `memory_txn.py abort` 标记本轮中止

## `prepare_compile_queue.py` 的职责

这个脚本不是编译器，它是一个**编译队列与目标登记工具**：

- `report`
  生成 dirty raw 的待编译队列
- `record-compiled`
  将模型本次实际更新到的 wiki 目标页面写回 `manifest.jsonl`
- `record-compiled-batch`
  批量写回多条 raw 对应的 `compiled_targets`
- `mark-processed`
  在编译完成后把 dirty 项标记为已处理

也就是说：

- 模型拥有语义判断和条目编写
- 脚本只负责安全记录“影响到了哪些目标页面”

## `compiled_targets`

`compiled_targets` 表示：

某条 raw 上次编译时，实际影响到了哪些 wiki 条目。

它的用途是：

- 让后续 raw 变更时只优先更新相关条目
- 避免重复建条目
- 让增量重编译更精确、更省 token

## 各类条目定位

- `episodes`：时间导向事件摘要
- `preferences`：用户偏好，偏“做什么”
- `style`：表达和协作风格，偏“怎么说”
- `truths`：长期稳定事实与硬约束
- `profile`：用户长期画像
- `entities`：反复出现的实体
- `relations`：实体与偏好/事实之间的结构化关系
