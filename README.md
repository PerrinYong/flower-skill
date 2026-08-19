# 选花 Skill

一个以中国与东亚文化语义数据为核心的选花 LLM Agent Skill。

它解决的不是“背诵一种花的唯一花语”，而是：根据收花人、关系阶段、想表达的心意、审美、场合和现实约束，选择合适的花材、颜色和花束方向，并解释文化冲突与风险。

## 当前能力

- 67 种规范花材及植物元素；
- 16 类颜色；
- 150 条带文化区域、证据和推荐状态的寓意声明；
- 21 条可执行风险规则；
- 10 条中国传统及现代组合寓意；
- 33 条来源记录；
- 中国、日本、韩国、全球现代花礼和少量历史语境；
- SQLite 结构化查询、FTS5/LIKE 兼容检索、风险规则匹配；
- JSONL → SQLite 可重复构建和完整性校验。

## 核心原则

```text
安全与明确禁忌
> 对方真实偏好
> 关系与表达强度
> 地区文化语义
> 审美与场合
> 预算和交付
> 朵数、年龄与性别弱信号
```

买花者、花店和代人咨询者使用同一套信息与判断流程，不设置不同模式。

## 结构

```text
flower-skill/
├── SKILL.md                         Agent 入口与强制决策流程
├── data/
│   ├── flower_meanings.sqlite       运行时事实源
│   ├── flower_meanings.jsonl        可审阅源记录
│   ├── flower_meanings.md           研究报告与来源目录
│   └── manifest.json                发布完整性
├── scripts/
│   ├── flower_data.py               查询、风险匹配与校验
│   └── build_database.py            从 JSONL 重建 SQLite
├── references/                      决策、工具和数据模型文档
├── tests/                            标准库回归测试
└── agents/openai.yaml               Skill UI 元数据
```

## 快速验证

仅需要 Python 3.10+，不依赖第三方包：

```bash
python scripts/flower_data.py summary
python scripts/flower_data.py validate
python -m unittest discover -s tests -v
```

## 查询示例

查询中国现代语境中的粉色玫瑰：

```bash
python scripts/flower_data.py claims --flower 玫瑰 --color 粉色 --regions CN,global-modern --occasion qixi --with-sources
```

检查中国七夕黄菊风险：

```bash
python scripts/flower_data.py risks --regions CN --context-json '{"flower_id":"chrysanthemum","color_id":"yellow","occasion":"qixi"}'
```

查询包含牡丹的中国组合语义：

```bash
python scripts/flower_data.py combinations --region CN --component 牡丹 --with-sources
```

详细用法见 [工具参考](references/tool-reference.md)，数据字段与维护方法见 [数据模型](references/data-model.md)。

## 数据边界

这是一套可用于 Skill 原型和实际推荐的 v0.1 基线，不是全球花俗的穷尽版。尤其需要继续扩展韩国现代送花礼俗、中国地方与少数民族花俗、港台差异、完整宠物毒性、染色及永生花商品语义，以及独立的朵数寓意数据。

花语不是自然科学常量。任何输出都应保留文化区域、证据等级、冲突和场合边界。

