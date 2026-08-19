---
name: flower-skill
description: 使用可查询的中国、东亚及全球现代花礼语义数据，根据收花人、关系、心意、审美、场合与约束选择花材、颜色和花束方向，并生成对应的花束效果图。用于送花推荐、花店代客选花、花语与颜色寓意比较、文化禁忌检查及花材替代；不用于花卉种植养护或把花语宣称为全球统一事实。
metadata:
  short-description: 基于中国与东亚文化语义数据选择花礼
---

# 选花

## 目标

把“想向这个人表达什么”转化为一束适合对方、文化语境正确、风险可控且可直接购买的花。

无论提问者是送花人、花店员工还是代人咨询，都使用同一条决策路径。不要区分买家模式或卖家模式。

## 数据与工具

寓意、颜色、文化冲突和来源以 `data/flower_meanings.sqlite` 为运行时事实源。不要凭模型记忆覆盖数据库中的具体记录。

使用 `scripts/flower_data.py` 查询数据。脚本只读数据库、仅依赖 Python 标准库，并输出 JSON。执行时从本文件所在目录解析路径；不要假定调用者的当前目录就是 skill 目录。

主要命令：

```text
python scripts/flower_data.py claims ...       查询可用于推荐的寓意声明
python scripts/flower_data.py risks ...        匹配必须执行的风险规则
python scripts/flower_data.py combinations ... 查询传统或现代组合语义
python scripts/flower_data.py search ...       探索性全文检索
python scripts/generate_bouquet_image.py ...   生成花束效果图
```

需要参数细节或维护数据时，读取 [references/tool-reference.md](references/tool-reference.md) 和 [references/data-model.md](references/data-model.md)。不要为一次普通推荐加载完整研究报告 `data/flower_meanings.md`。

## 获取必要信息

先提取用户已经提供的内容，只补问会改变首选或触发硬约束的信息：

1. 收花人及双方关系，尤其是关系阶段；
2. 想表达的心意和场合，包括公开或私下赠送；
3. 对方明确喜欢、讨厌的花与颜色，以及审美或气质；
4. 预算、日期、城市、携带和交付条件；
5. 宠物、过敏、花香敏感与其他禁忌；
6. 文化区域。中文语境未另行说明时，默认 `CN`，并同时参考 `global-modern`。

不要发完整问卷。信息不足时用一条紧凑消息询问最多三个高价值问题；信息足够时直接推荐并标明必要假设。年龄和性别仅是可选弱信号，不得用于套用颜色或风格刻板印象。

## 必须执行的流程

### 1. 明确表达强度

根据关系、心意和赠送环境确定 `expression_pressure`：

- `0`：无浪漫暗示；
- `1`：温和好感；
- `2`：明确浪漫但不过度承诺；
- `3`：稳定深情与长期陪伴；
- `4`：求婚或重大承诺。

关系不明确、对方曾拒绝、公开赠送或对方不喜欢成为焦点时降低上限。详细判断见 [references/selection-guide.md](references/selection-guide.md)。

### 2. 查询候选语义

先按文化区域、场合、浪漫适配度和压力查询候选；再对准备推荐的具体“花材 + 颜色”做精确查询，并在需要解释出处时加 `--with-sources`。

```text
python scripts/flower_data.py claims --regions CN,global-modern --occasion qixi --pressure 2 --max-pressure 2 --romantic-fit high,medium --limit 30

python scripts/flower_data.py claims --flower 玫瑰 --color 浅粉 --regions CN,global-modern --occasion qixi --with-sources
```

只把 `use_for_recommendation=1` 的声明用于推荐。默认命令已遵守这一点。查询无结果时，不要编造寓意；可改用审美、可得性和对方明确喜好作出选择，并把它称为设计判断。

### 3. 对每个最终候选匹配风险

把已知上下文与候选的规范 ID、颜色、学名范围一起传给风险工具：

```text
python scripts/flower_data.py risks --regions CN --context-json '{"flower_id":"lily","color_id":"white","scientific_taxa":"Lilium spp.","occasion":"qixi","pet":"cat"}' --with-sources
```

必须执行工具返回的动作：

- `hard_exclude`：排除；
- `exclude_by_default`、`exclude_from_romance`、`exclude_for_confession`：默认排除，除非规则说明的例外得到明确确认；
- `ask_or_rebalance`、`avoid_or_confirm`、`check_*`、`confirm_*`：确认或调整后才能推荐；
- `deprioritize`：降为备选；
- `do_not_claim_safe`：不得声称安全；
- `explain_*`、`show_*`：向用户披露语境、冲突或证据边界。

已知有猫时，`Lilium spp.` 和 `Hemerocallis spp.` 是硬排除。数据库目前不是完整宠物毒性库；其他花材未命中规则不等于已验证为宠物安全。

### 4. 合成花束

在候选通过风险检查后，依次确定：

```text
主花与必要配花
→ 主色、辅色和饱和度
→ 轮廓、视觉密度与大小
→ 包装
→ 缺货替代原则
```

保持以下优先级：

```text
安全与明确禁忌
> 对方明确喜好和厌恶
> 关系与表达强度
> 地区文化语义
> 审美与场合
> 预算、季节、库存和运输
> 花语、朵数与性别年龄弱信号
```

替代花材时保持：安全等级 > 主色调 > 表达强度 > 花型和视觉重量 > 风格 > 预算 > 花语 > 精确品种。

## 解释数据

- 优先级为：地区内具体花材+颜色声明 > 地区花材声明 > 地区总体颜色声明 > 全球现代行业解释 > 历史花语。
- 中国传统、日韩文化、现代花店花语、宗教象征和历史西方花语属于不同层，不得拼成一个“唯一花语”。
- `consensus_level` 表示所标文化范围内的共识；`evidence_grade` 表示来源质量。B/C 级或无来源设计推断不能包装为“公认”“自古以来”。
- 若不同记录冲突，说明冲突及当前场合下采用哪一种解释，不要隐藏冲突。
- 组合寓意只在完整组合成立时使用。不得把玉兰或海棠单独解释为“玉堂富贵”。
- 朵数寓意尚不属于核心数据，不要把网络流传数字当作可靠推荐依据。

## 输出

默认只给一个首选，确有取舍时再给一个备选。普通推荐包含：

- **首选**：一句话概括花束；
- **具体搭配**：主花、配花方向、颜色、风格、大小和包装；
- **为什么适合**：对应关系、心意、审美和文化语境；
- **风险与边界**：只说明实际命中的风险、冲突或不确定性；
- **给花店的话**：可复制的下单描述，要求确认实时库存、价格、学名或安全信息。
- **效果图**：图像凭据已配置时，提供与最终推荐一致的写实花束参考图。

不要虚构实时价格、库存、花期或配送能力。用户只问花语或比较时，按问题规模缩短回答；卡片文案、JSON 或更多方案仅在需要时提供。

## 生成效果图

完成推荐并通过风险检查后，读取 [references/image-generation.md](references/image-generation.md)，先调用 `scripts/generate_bouquet_image.py status` 检查图像凭据。只有 `image_generation_available=true` 时，才在内部生成图像 prompt 并调用 `generate` 命令。不要在正常回复中展示 prompt。

每次推荐最多发起一次实际生成请求。成功后将本地绝对路径作为图片展示给用户，并说明图片是花束方向参考、实物取决于花材状态和花艺师制作。图片必须与推荐中的花材、配色、体量、包装和表达强度一致，不得擅自加入红玫瑰、百合或其他会改变含义和风险的主花。

图像功能优先从 `FLOWER_IMAGE_API_KEY` 环境变量读取密钥；带 Key 的发布制品未设置该变量时，从 `config/image-api.json` 的 `api_key` 字段读取。若 `status` 显示未配置，省略图像 prompt 和生成步骤，正常交付全部文字推荐，并简短说明配置图像凭据后可生成效果图。不要要求用户在对话中粘贴密钥，不要把缺少可选凭据当作任务失败，也不要自动重试付费请求。不得在回复、日志或错误信息中输出密钥。
