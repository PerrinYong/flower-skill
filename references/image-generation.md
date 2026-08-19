# 花束效果图生成

本文件仅在完成选花推荐后读取。图像用于帮助用户理解花束方向，不是库存承诺、商品照片或最终实物保证。

## 调用条件

仅在以下条件都满足时生成：

1. 已确定一个首选花束；
2. 主花、配花方向、颜色、体量、轮廓和包装已经明确；
3. 每个最终花材已经过风险规则检查；
4. `python scripts/generate_bouquet_image.py status` 返回 `image_generation_available=true`。

普通花语查询、文化解释、选项比较或信息不足时不生成图片。

## 凭据检查

在组织图像 prompt 之前运行：

```bash
python scripts/generate_bouquet_image.py status
```

若返回 `image_generation_available=false`，不要生成 prompt，也不要调用图像 API。正常交付文字推荐，并用一句话说明用户配置 `FLOWER_IMAGE_API_KEY` 后可启用效果图。缺少图像凭据是可选能力未启用，不是推荐任务失败。

## 隐藏 prompt

在内部组织英文 prompt，不在正常回复中展示，除非用户明确索要。prompt 必须包含：

```text
Use case: product-mockup
Asset type: realistic florist bouquet concept image
Primary request: 与推荐完全一致的花束
Subject: 主花、配花、叶材及各自视觉占比
Color palette: 主色、辅色、点缀色、饱和度
Style: 气质、轮廓、密度、大小和不对称程度
Wrapping: 包装材质、颜色、缎带
Composition: 完整花束可见，适合花店参考
Lighting: 中性或与审美匹配的产品摄影光线
Constraints: 花店可复现、植物形态真实、无人物、无文字、无商标、无水印
Avoid: 被排除的花材、颜色、包装、体量和文化风险
```

不要用抽象形容词代替具体花材。若推荐是“雾蓝绣球 + 蓝紫洋桔梗 + 少量飞燕草”，prompt 必须明确这三类花材及比例，不能只写“蓝色浪漫花束”。

不得要求模型生成无法验证的精确商品、商标包装或指定花店作品。对自然界少见的颜色，明确要求自然花色或真实可制作的染色效果，并与文字推荐保持一致。

## 调用

从 skill 根目录运行：

```bash
python scripts/generate_bouquet_image.py generate --prompt-stdin --out output/imagegen/<semantic-name>.png
```

通过标准输入传入 prompt，避免把完整 prompt 放入进程参数。默认配置：

- API Base：`https://ai.centos.hk`
- Endpoint：`POST /v1/images/generations`
- Model：`gpt-image-2`
- Size：`1024x1536`
- Output：PNG

脚本兼容 `b64_json` 和 URL 返回形式。若目标文件已存在，默认失败而不是覆盖。

## 失败策略

- 一个推荐任务最多进行一次付费生成调用；
- 401/403：报告鉴权失败，建议检查或旋转本地密钥；
- 400：报告模型或参数不兼容，不自动换模型；
- 429：报告配额或限流，不自动重试；
- 5xx、超时或下载失败：保留文字推荐并报告图片暂不可用；
- 不从 `gpt-image-2` 静默切换到其他模型。

无论成功或失败，都不得在日志、错误消息或用户回复中输出 API Key。

## 密钥来源

源码仓库的 `config/image-api.json` 不保存密钥。发布包有两种模式：默认包把 Key 仅写入 ZIP 内的配置副本；`--without-api-key` 包不含 Key，由用户自行配置。运行时解析顺序为：

1. `FLOWER_IMAGE_API_KEY` 环境变量；
2. `config/image-api.json` 的 `api_key` 字段；
3. 两者都不存在时跳过生图并保留完整文字推荐。

环境变量优先，便于在不重打包的情况下轮换或临时覆盖制品中的 Key。不要在对话、命令行参数或普通日志中传递 Key。

## 展示

文字推荐在前，图片在后。使用生成文件的绝对路径渲染，并附一句：

> 效果图仅展示花材、配色与构图方向，最终实物以花店当日花材和制作为准。
