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
- 使用 `gpt-image-2` 为最终推荐生成写实花束效果图。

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
│   ├── build_database.py            从 JSONL 重建 SQLite
│   ├── generate_bouquet_image.py    调用图像 API 生成效果图
│   └── package_skill.py              构建含运行配置的发布 ZIP
├── config/image-api.json            无密钥的图像 API 配置
├── references/                      决策、工具和数据模型文档
├── tests/                            标准库回归测试
├── agents/openai.yaml               Skill UI 元数据
└── package.bat                      Windows 一键打包入口
```

## 快速验证

仅需要 Python 3.10+，不依赖第三方包：

```bash
python scripts/flower_data.py summary
python scripts/flower_data.py validate
python -m unittest discover -s tests -v
```

## 图像 API

工程使用已验证的 OpenAI 兼容接口：

```text
API Base: https://ai.centos.hk
Endpoint: POST /v1/images/generations
Model: gpt-image-2
```

密钥不会写入仓库。使用前在当前进程设置环境变量：

PowerShell：

```powershell
$env:FLOWER_IMAGE_API_KEY = "your-key"
```

Bash：

```bash
export FLOWER_IMAGE_API_KEY="your-key"
```

验证鉴权和模型：

```bash
python scripts/generate_bouquet_image.py status
python scripts/generate_bouquet_image.py models
```

生成图片：

```bash
python scripts/generate_bouquet_image.py generate --prompt-file bouquet-prompt.txt --out output/imagegen/bouquet.png
```

Skill 在完整推荐后先检查凭据。未配置 Key 时正常输出全部文字推荐并跳过生图；已配置时才内部生成 prompt，并通过标准输入调用工具。正常回复不展示该 prompt。每次推荐最多调用一次实际生图，避免意外重复计费。

## 构建发布包

Windows 下支持两种制品模式。

不带 API Key，适合公开发布到 Skill 平台，由使用者自行配置：

```powershell
.\package.bat --without-api-key
```

输出 `dist/flower-skill-0.1.0-no-key.zip`。制品不包含 `api_key`；用户未配置 `FLOWER_IMAGE_API_KEY` 时，Skill 省略效果图步骤，不影响选花推荐。

内置 API Key，适合受控分发：

```powershell
.\package.bat
```

脚本会隐藏读取 API Key，并生成 `dist/flower-skill-0.1.0.zip`。Key 仅写入 ZIP 内的 `config/image-api.json` 副本。

两种 ZIP 的根目录都是 Skill 根目录，包含 `SKILL.md`、运行时脚本、数据、配置和参考文档；测试、缓存、输出图片和 Git 文件不会进入制品。源码配置始终不被改写。

自动化环境可预先设置 `FLOWER_IMAGE_API_KEY`，也可用 `--key-file` 从独立文本文件读取。不要把 Key 作为命令行参数：

```powershell
$env:FLOWER_IMAGE_API_KEY = "your-key"
.\package.bat --version 0.1.0 --force
Remove-Item Env:FLOWER_IMAGE_API_KEY
```

上传前详见 [发布与打包](references/packaging.md)。带 Key 制品含明文凭据，必须按密钥管理；公开市场优先使用 `--without-api-key` 制品。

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

详细用法见 [工具参考](references/tool-reference.md)、[图像生成](references/image-generation.md)、[发布与打包](references/packaging.md) 和 [数据模型](references/data-model.md)。

## 数据边界

这是一套可用于 Skill 原型和实际推荐的 v0.1 基线，不是全球花俗的穷尽版。尤其需要继续扩展韩国现代送花礼俗、中国地方与少数民族花俗、港台差异、完整宠物毒性、染色及永生花商品语义，以及独立的朵数寓意数据。

花语不是自然科学常量。任何输出都应保留文化区域、证据等级、冲突和场合边界。
