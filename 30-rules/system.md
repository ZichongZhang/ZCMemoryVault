# System Rules

## 定位

MemoryVault 是本地外置长期记忆系统。

它不是每轮都默认读取的知识库，而是：

- 在需要时恢复用户历史上下文
- 维护用户长期偏好、风格、事实、实体与关系
- 为 Codex / Claude 等 agent 提供可追溯记忆

## 三层结构

| 层 | 路径 | 职责 |
|---|---|---|
| Raw | `10-raw/` | 原始证据层 |
| Wiki | `20-wiki/` | 编译后的长期记忆层 |
| Rules | `30-rules/` | 唯一真相源规则层 |

## 关键原则

- 默认任务优先
- 记忆读取主路径是 `20-wiki/index.md -> 分类 index -> 条目 -> 必要时 raw`
- 记忆读取必须服务当前 task anchor，不能改变当前任务目标
- 记忆读取由 `memory_read.py` 做脚本级预算和 loop 限制
- raw 写入由 `memory_capture.py` 做候选/确认式写入
- 整理记忆由 `memory_txn.py` 做事务锁和 staging
- `20-wiki/index.md` 由模型维护，脚本只做校验与机器索引
- `dirty` 由 `manifest.jsonl + sha256` 判断
- 聊天 raw 与笔记 raw 分开管理
- 不保存思维链、中间推理或内部草稿
- 核心默认偏好通过 promotion 流程受控回写到部署版 `AGENTS.md` managed block
