# 数据工具参考

所有命令均从 skill 根目录示例。脚本只读 SQLite，并输出 UTF-8 JSON。

## 概览与校验

```bash
python scripts/flower_data.py summary
python scripts/flower_data.py validate
```

`validate` 检查 SQLite 完整性、外键、JSONL 与数据库 ID/计数一致性、来源引用、推荐视图、压力范围、FTS 状态和发布文件校验和。

## 查询寓意声明

```bash
python scripts/flower_data.py claims \
  --flower 玫瑰 \
  --color 粉色 \
  --regions CN,global-modern \
  --occasion qixi \
  --pressure 2 \
  --max-pressure 2 \
  --romantic-fit high,medium \
  --with-sources
```

参数：

- `--flower`：规范 ID、中文名、英文名或中文别名；
- `--color`：颜色 ID、中英文名；
- `--regions`：按优先级排列的文化区域；
- `--occasion`：支持 `qixi`、`birthday`、`anniversary`、`confession` 等及常见中文；
- `--pressure`：期望表达压力，用于排序；
- `--max-pressure`：硬性压力上限；
- `--romantic-fit`：`high,medium,contextual,low,avoid`；
- `--include-non-recommendation`：仅研究或维护时使用；
- `--include-avoid`：仅解释冲突时使用；
- `--with-sources`：附带来源标题、发布者、等级和 URL；
- `--limit`：默认 20，最大 100。

默认只返回 `use_for_recommendation=1`，并排除当前场合明确标为 avoid 的声明。

## 匹配风险规则

```bash
python scripts/flower_data.py risks \
  --regions CN \
  --context-json '{"flower_id":"chrysanthemum","color_id":"yellow","occasion":"qixi"}' \
  --with-sources
```

常用上下文字段：

```json
{
  "flower_id": "lily",
  "color_id": "white",
  "scientific_taxa": "Lilium spp.",
  "occasion": "qixi",
  "pet": "cat",
  "pet_present": true,
  "dominant_color": "white",
  "dominant_colors": ["white", "yellow"],
  "stem_count": 4,
  "pattern": "striped",
  "symbolism_requested": true
}
```

不传 context 时列出符合地区和严重度筛选的所有启用规则：

```bash
python scripts/flower_data.py risks --regions CN --severities critical,high
```

## 查询组合寓意

```bash
python scripts/flower_data.py combinations --region CN --component 牡丹 --with-sources
```

组合字段使用规范花材 ID；工具会把中文名和别名解析为 ID。

## 探索性检索

```bash
python scripts/flower_data.py search "长寿"
```

运行时支持 FTS5 时优先使用全文索引，否则自动退回 `LIKE`。结构化推荐应优先使用 `claims`，不要只凭全文命中排序。

## 重建数据库

JSONL 是可审阅的源记录，SQLite 是运行时产物：

```bash
python scripts/build_database.py --output path/to/new.sqlite
```

默认拒绝覆盖现有文件。只有明确需要替换目标时才使用 `--force`；构建过程先写临时文件，验证通过后原子替换。

