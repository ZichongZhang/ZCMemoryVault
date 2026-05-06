# Organize Memory Rules

这是一个兼容入口文件。

当前项目中的“整理与编译记忆”主规则，请优先阅读：

- `30-rules/compile-memory.md`
- `30-rules/index-maintenance.md`
- `30-rules/promotion.md`

## 使用说明

当用户命中整理触发词时：

1. 先创建整理事务：

```powershell
python .\50-scripts\memory_txn.py begin --trigger "整理记忆"
```

2. 生成编译队列：

```powershell
python .\50-scripts\prepare_compile_queue.py report
```

3. 根据 `compile-memory.md` 执行：
   - Stage A：`raw -> episodes`
   - Stage B：`raw / episodes -> preferences / style / truths / profile / entities / relations`

4. 再根据 `index-maintenance.md` 维护：
   - `20-wiki/index.md`
   - 各分类 `index.md`

5. 如果存在可提升内容，再根据 `promotion.md`：
   - 写入 `promotion-candidates.jsonl`
   - 由 `apply_promotion.py` 受控回写到部署版 `95-deploy/.codex/AGENTS.md`

6. 成功完成校验后提交事务：

```powershell
python .\50-scripts\memory_txn.py commit --run-id <run-id>
```

7. 中途失败时中止事务：

```powershell
python .\50-scripts\memory_txn.py abort --run-id <run-id> --reason "<原因>"
```
