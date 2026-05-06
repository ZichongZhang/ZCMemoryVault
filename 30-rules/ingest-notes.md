# Ingest Notes Rules

## 目标

把外部个人笔记导入为 `raw-note`，纳入 MemoryVault 的编译链。

## 导入方式

### 显式导入

使用 `import_note_file.py`：

```powershell
python .\50-scripts\import_note_file.py --source D:\notes\idea.md --title "记忆系统想法"
```

### 手动放入 inbox

将笔记放到：

- `10-raw/notes/inbox/`

然后运行：

```powershell
python .\50-scripts\sync_raw_state.py --prune-missing
```

## 原则

- 外部原始笔记文件不直接修改
- MemoryVault 内生成模板化副本
- 导入后的正式原始笔记位于 `10-raw/notes/imported/`
- dirty 由状态层判断，不由模型主观判断

## certainty

- `explicit`：明确表达，可高优先级参与编译
- `tentative`：草稿或暂时想法，不应直接覆盖长期 truths
