# Index Maintenance Rules

## 原则

- `20-wiki/index.md` 由模型维护为主
- 各分类 `index.md` 也由模型维护为主
- 脚本只负责机器索引和校验，不直接重写 Markdown 索引页

## 脚本职责

- `build_index.py`：生成 `_catalog.json`
- `validate_index.py`：输出索引校验报告

## 模型职责

- 更新根 `index.md`
- 更新分类 `index.md`
- 保证新增条目被相关 index 收录
