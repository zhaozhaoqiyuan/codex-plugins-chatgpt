# Codex 原生账号插件市场

面向使用 ChatGPT 账号登录的 Codex Desktop 用户，基于现有 API 仓库构建。仓库：`zhaozhaoqiyuan/codex-plugins-chatgpt`。支持 Windows 10/11 x64，安装器需要支持插件命令的 Codex CLI 0.171.0 或更新版本及 Git。

## 客户安装

下载本仓库 ZIP，解压后双击 `install-all.cmd`，自动添加 GitHub 市场、批量安装插件、注册登录时和每小时更新任务。完成后重启 Codex 或开启新会话。

仅在界面中添加市场会显示目录，**不会自行执行本仓库的安装脚本**。客户需要运行一次批量安装入口，之后按计划更新。

PowerShell 一次安装命令：

```powershell
$ErrorActionPreference = 'Stop'
$setupDir = Join-Path $env:TEMP ('CodexChatGptSetup-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $setupDir | Out-Null
$baseUrl = 'https://raw.githubusercontent.com/zhaozhaoqiyuan/codex-plugins-chatgpt/main/tools'
foreach ($file in @('install.ps1', 'sync.ps1')) {
    Invoke-WebRequest -UseBasicParsing -Uri "$baseUrl/$file" -OutFile (Join-Path $setupDir $file) -TimeoutSec 60
}
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $setupDir 'install.ps1')
if ($LASTEXITCODE -ne 0) { throw '安装失败，请查看上方错误及安装日志。' }
```

## 分类与清单

市场共 **85 项插件、181 个技能入口**：79 项复用，4 项完整上游包，1 项 Context7 适配，1 项 Figma 官方源引用。技能数包含 Figma 下载后的 12 项，不包含官方托管运行时。

| 分类 | 市场插件数 | 主要内容 |
| --- | --- | --- |
| 办公效率 | 8 | Excel、Word、PPT、PDF；另外检测官方 Spreadsheets、Presentations |
| 学习研究 | 5 | 翻译、学习计划、知识、论文和文献 |
| 数据分析 | 5 | 表格整理、统计、图表、业务数据 |
| 金融研究 | 5 | 研究资料与本地财务计算 |
| 编程开发 | 7 | 原开发工具加 Context7、完整 Supabase 和 Vercel |
| 内容创作 | 11 | 原创作工具加完整 Remotion、HyperFrames、Figma |
| 日常自动化 | 3 | GitHub、本地文件、笔记；另外检测官方 Browser、Computer Use |
| 其他 | 41 | 其他通用技能；六个旧参考适配包已由完整包或官方运行时替代 |

详见 [插件清单](插件清单.md) 和 `native-plugins.json`。中文目录保持分类，插件内部 ID 稳定。

## 本次原生插件

| 插件 | 来源与使用条件 |
| --- | --- |
| Context7 | 本市场维护的 Codex MCP 适配，连接 Upstash 官方服务；额度和授权由 Context7 决定 |
| Supabase | OpenAI 公共插件库完整包，含 MCP、app 和两项技能；客户首次使用需要自己的 Supabase 授权 |
| Vercel | OpenAI 公共插件库完整包，含 MCP、app 和开发技能；需要自己的 Vercel 授权 |
| Remotion | 上游 Codex 技能包；项目还需要 Node、npm 依赖和渲染环境，渲染引擎的许可另计 |
| HyperFrames | 上游 Codex 技能包；CLI 需要 Node 22+、FFmpeg；语音等服务可能需要独立授权 |
| Figma | 官方 Git 子目录引用，固定提交；含设计、Motion、Slides 等 12 项技能。需要 Figma 授权与文件权限；Motion 另需账号开启 `metronome` 功能 |
| Spreadsheets / Presentations | 由 `openai-primary-runtime` 提供；先检测，已有则跳过，客户端提供但未装时调用官方安装入口 |
| Browser / Computer Use | 由 `openai-bundled` 提供；检测和使用客户端官方安装入口，不复制专有运行时 |

Browser Use 指 Codex 原生 Browser，与 `browser-use/browser-use` 开源 Python 项目不同，没有冒名替代。

ChatGPT 登录不自动授权第三方服务，也不会解锁套餐、平台支持、服务额度或功能标记。官方能力缺失时会在日志与 `native-status.json` 中标记 `unavailable`，需要客户端提供相应能力后重试。

## 去重、更新和配置

相同 ID 已从 API 市场或已知官方市场安装时，安装器跳过重复安装，保留启用状态，仍由其原市场负责更新。旧 API“参考版”与完整连接器能力不同，不作为已安装完整插件的证据。

GitHub main 是本市场版本源。提高插件 manifest 的 `version` 后，客户端自动安装更高版本；同版本不覆盖、低版本不回退、禁用项保持禁用。完整上游包先核对 SHA256；自有本地工具先执行健康检查。单项失败记录日志并继续其他项，下次重试。

Figma 固定在 `openai/plugins` 提交 `981b02c0c44058b595f3b4180002c3ae3c806d40`。发布升级时同时更新市场 `source.sha`、上游 manifest 快照及 `native-plugins.json` 的提交与版本；客户端不直接跟随未审核的上游 main。官方托管运行时由 Codex 应用管理版本。

更新器与日志保存在 `%LOCALAPPDATA%\CodexChatGptMarket`。通用工具继续使用 `%LOCALAPPDATA%\CodexApiPlugins` 的独立配置和依赖环境，以兼容已有客户并避免重复准备环境。

更新备份和恢复缓存里的 `config/`、`.env`、`settings.local.json`、`config.local.json`、`.mcp.local.json`。其他自定义配置放在上述保留位置或插件缓存之外。OAuth 凭据保留在客户自己的 Codex 配置中，安装器不切换模型、API 地址、密钥或登录方式。

## 验证和许可

本次验证范围、网络下载结果和账号服务限制见 [原生版验收记录](原生版验收记录.md)。旧 `验收记录.md` 与分类的历史验证文档属于 API 基线，不代表原生账号端到端验收。

安装脚本使用根目录 MIT 许可；第三方包保留各自许可。四个完整包的文件逐一与 GitHub 固定提交核对，记录在各插件 `upstream-source.json`。Figma 使用 Figma Developer Terms，通过官方 Git 源安装，没有重新发布其源码；官方专有浏览器和电脑接管运行时也没有复制上传。
