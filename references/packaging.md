# 发布与打包

## 制品目标

`package.bat` 构建一个可移植的 ZIP。它采用最小通用 Skill 布局：`SKILL.md` 位于 ZIP 根目录，相对路径下保留其实际使用的文档、数据、配置和 Python 工具。

```text
flower-skill-<version>.zip
├── SKILL.md
├── package-manifest.json
├── README.md
├── agents/openai.yaml
├── config/image-api.json
├── data/
├── references/
└── scripts/
```

这不是 Coze 工作流画布的导入包，不包含 `workflow/*.yaml`。目标平台必须支持 Agent Skill 的文件和 Python 工具执行；若平台只接受工作流 DSL，需要另做平台适配层，不能仅靠改 ZIP 目录名解决。

## 一键构建

在 Windows PowerShell 或 CMD 中，从工程根目录运行：

```powershell
.\package.bat
```

未设置环境变量时，脚本使用隐藏输入读取 Key。默认输出：

```text
dist/flower-skill-0.1.0.zip
```

常用参数：

```powershell
.\package.bat --version 0.2.0
.\package.bat --output D:\releases\flower-skill.zip
.\package.bat --key-file C:\secure\flower-image-key.txt
.\package.bat --force
```

不提供 `--api-key` 参数，避免 Key 出现在 shell 历史、进程列表或自动化日志。非交互式构建使用环境变量或 `--key-file`。

## 密钥注入与运行时行为

仓库中的 `config/image-api.json` 没有 `api_key`。打包器在内存中读取配置、加入该字段，然后直接写进临时 ZIP；它不会生成带 Key 的未压缩目录，也不会改写源码配置。

发布包内的结构示意：

```json
{
  "api_base": "https://ai.centos.hk",
  "model": "gpt-image-2",
  "key_env": "FLOWER_IMAGE_API_KEY",
  "api_key": "<injected-at-package-time>"
}
```

图像工具优先使用 `FLOWER_IMAGE_API_KEY`，没有环境变量时才使用 `api_key`。这允许平台通过 Secret 覆盖内置 Key，也允许先上传制品、后续通过平台配置轮换凭据。

## 制品内容与校验

打包器只收入运行所需内容：

- `SKILL.md`、`README.md` 和 `agents/openai.yaml`；
- `config/image-api.json` 的制品副本；
- `data/` 和 `references/` 中的发布文件；
- 数据查询、数据库重建、图像生成三个 Python 工具。

以下内容不会进入 ZIP：测试、`.git`、`output/`、`dist/`、`__pycache__`、临时文件和数据库 WAL/SHM 文件。

`package-manifest.json` 记录入口、版本、Python 版本、文件大小和 SHA-256。打包器先回读临时 ZIP，逐文件比对内容并检查压缩完整性，验证通过后才原子替换最终制品。命令成功后也输出整个 ZIP 的 SHA-256，上传后可据此检查文件是否发生变化。所有脚本只依赖 Python 3.10+ 标准库。

发布前运行：

```powershell
python -m unittest discover -s tests -v
python scripts\flower_data.py validate
```

## 平台检查清单

上传到 Coze 或其他平台前确认：

1. 平台把 ZIP 根目录识别为 Skill 根目录，并能读取 `SKILL.md`；
2. 平台允许运行 Python 3.10+，且保留 SQLite 文件和相对目录；
3. 运行容器允许访问 `https://ai.centos.hk`；
4. 平台能够把生成的本地图片作为用户可见文件返回；
5. 若平台会公开制品文件或允许下载原包，不要嵌入长期有效的 Key，改用平台 Secret；
6. 为发布 Key 设置独立额度、模型限制和可用范围，发生泄露时可以单独吊销。

## 安全边界

“Key 放入配置”意味着任何能读取或下载 ZIP 的主体都可能取得该 Key。ZIP 压缩不是加密。`dist/` 已被 Git 忽略，但这不能替代平台访问控制。

建议每个平台使用独立 Key，限制只允许图像模型，并设置合理额度。Key 轮换后重新打包，或在平台 Secret 中设置 `FLOWER_IMAGE_API_KEY` 覆盖旧值。
