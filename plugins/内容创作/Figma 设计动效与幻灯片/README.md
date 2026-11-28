# Figma 设计、动效与幻灯片

市场引用 OpenAI 公开插件仓库的原版 Figma 插件，固定到 source.json 中的提交；安装由 Codex 从上游完成。
本文件夹保存维护元数据，不重新发布 Figma 源码。其许可是 Figma Developer Terms，不是 MIT。
上游：https://github.com/openai/plugins/tree/981b02c0c44058b595f3b4180002c3ae3c806d40/plugins/figma
条款：https://www.figma.com/legal/developer-terms/

该版本包含设计生成、设计转代码、Code Connect、FigJam、Motion 和 Slides 等 12 个技能。
Motion 需要 Figma 为客户账号开启 metronome 功能标记；未开放时，安装技能不能解锁该功能。
Slides 需要客户有对应文件权限；远端工具能力和 OAuth 授权由 Figma/Codex 提供。
已安装官方 Figma（包含远端 20.0.0）的客户会跳过，不降级为这里的公共 2.0.20 版。
