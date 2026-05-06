# Promotion Rules

## 目标

从完整 MemoryVault 中筛选极少数长期稳定、几乎每轮都该生效的核心偏好，
受控写入部署版 `95-deploy/.codex/AGENTS.md` 的 managed core preferences。

核心默认偏好不再单独保存为 `core-user-defaults.md`，避免 Codex 每次为极短偏好额外读取文件。

## 可提升内容

- 回答语言
- 回答风格
- 任务优先规则
- 记忆读取习惯
- 输出结构偏好
- 其他稳定协作风格

## 不可提升内容

- 历史事件
- 项目进度
- 阶段性要求
- 文件路径
- 一次性任务约束
- 实体关系网络

## 提升流程

1. 模型在整理记忆后判断是否有可提升内容
2. 先写入 `40-state/promotion-candidates.jsonl`
3. 再由 `apply_promotion.py` 做受控回写到部署版 `AGENTS.md`

## 通过条件

- `stable = true`
- `confidence = high` 或 `candidate-high`
- 文本短小
- 无明显时效性
- 对大量任务都有效
- 每个方向最多保留 5 条
