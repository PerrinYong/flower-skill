# 数据模型与维护约定

## 文件角色

- `data/flower_meanings.jsonl`：规范、可审阅的源记录；
- `data/flower_meanings.sqlite`：运行时事实源，由 JSONL 可重复构建；
- `data/flower_meanings.md`：面向人的研究报告和来源目录；
- `data/manifest.json`：发布版本、计数和原始文件 SHA-256；
- `data/README.md`：数据发布摘要。

运行时查询 SQLite。维护时先更新 JSONL，再重建 SQLite、同步研究报告和 manifest，最后运行校验与测试。不要分别手工修改 JSONL 和 SQLite。

## SQLite 对象

### `sources`

来源元数据。`authority_grade` 表示当前项目对来源权威性的分级，不等同于内容在所有文化中的绝对正确性。

### `colors`

规范颜色词典。`any` 表示声明不限颜色，不是实际配色。

### `flowers`

规范花材与植物元素。`scientific_scope` 用于消除俗名歧义，但不能代替完整宠物毒性结论。`aliases_zh` 是 JSON 数组。

### `meaning_claims`

每行是一条限定语境的寓意声明，而不是某种花的唯一花语：

- `flower_id` 可为空：为空时表示总体颜色语义；
- `color_id`：具体颜色或 `any`；
- `culture_region`：`CN`、`JP`、`KR`、`global-modern` 等；
- `tradition_type`：传统象征、现代行业解释、历史花语、宗教或颜色语义等；
- `romantic_fit`：浪漫场景适配度；
- `expression_pressure`：0–4；
- `suitable_occasions`、`avoid_occasions`：JSON 数组；
- `consensus_level`：所标语境内的共识度；
- `evidence_grade`：证据等级；
- `use_for_recommendation`：是否允许直接参与推荐；
- `source_ids`：JSON 来源 ID 数组。

### `risk_rules`

可执行的硬排除、降权、确认或披露规则。`trigger_json` 是小型声明式条件：

- 普通键执行相等或成员匹配；
- `_in` 后缀表示上下文字段属于给定集合；
- 期望值和上下文值都是数组时，要求期望集合全部出现。

新增触发器形状时，必须先扩展 `scripts/flower_data.py` 的匹配器并加入测试。

### `combination_meanings`

组合、谐音、传统纹样和设计层组合语义。`components_json` 必须保存完整组合，避免单花误用组合寓意。

### `v_recommendation_claims`

只包含 `use_for_recommendation=1` 的声明，是推荐读取边界。

### `meaning_fts`

可选 FTS5 索引。某些 SQLite 运行时不支持 FTS5，业务逻辑不得依赖它；查询工具会自动降级。

## 维护流程

1. 在 JSONL 中新增或修订记录，保持 ID 稳定；
2. 为事实性声明补充来源，或明确降低证据等级；
3. 用新路径试构建数据库，不直接覆盖发布库；
4. 运行 `flower_data.py validate`；
5. 运行 `python -m unittest discover -s tests -v`；
6. 同步 Markdown 报告、manifest 计数和校验和；
7. 检查典型中国浪漫、日韩文化、宠物安全和冲突案例。

数据 v0.1 的已知边界以 `data/flower_meanings.md` 第 10 节为准。未覆盖不等于不存在含义或风险。

