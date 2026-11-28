# 原生账号版安装与更新

安装入口：根目录 `install-all.cmd`。仅安装、不注册计划任务：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\install.ps1 -NoSchedule
```

立即更新或检查：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\CodexChatGptMarket\sync.ps1" -Mode Update
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\CodexChatGptMarket\sync.ps1" -Mode Check
Get-ScheduledTask -TaskName 'Codex ChatGPT Plugins *'
```

更新器、`logs/`、`state.json`、`native-status.json` 位于 `%LOCALAPPDATA%\CodexChatGptMarket`。通用插件的环境和配置沿用 `%LOCALAPPDATA%\CodexApiPlugins`。API 版更新任务与本任务独立。

已有 API/官方市场的同 ID 插件跳过，由原市场继续更新；禁用项保持禁用。官方能力缺失标记 `unavailable`，不代表全部项目已可用。OAuth 与服务额度由客户首次授权。

发布升级提高 manifest 版本。四个完整上游包更新时同步核对 `upstream-source.json`；Figma 同步更新 Git SHA、manifest 快照和 `native-plugins.json`。更新器本体保存在本地，功能升级需要重新运行安装入口；计划任务只更新市场和插件，不直接执行网络中的新版更新器。

测试可设置进程级 `CODEX_API_PLUGIN_CACHE`，运行 `tests/native_market.py <仓库> <输出目录>`。可用 `--figma-source <已核对的公共 Figma 包>` 创建本地 Git 镜像测试子目录安装；这不验证 GitHub 传输。测试使用隔离 Codex home 和假密钥，不动当前真实登录配置。
