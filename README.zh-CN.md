# Tsibec-quota-tools

[English](README.md)

几个对付 AI 5 小时额度（Claude Code、Codex）的小工具：在合适的时间开窗口，记下额度用得有多快，干活时顺手盯着还剩多少。

## 1. 预热：把重置挪到一天中间

5 小时窗口从你发第一条消息时开始算。要是 9:00 才开始，14:00 才重置，往往正好是你用完的时候。早上 6:00 先发一句很短的话，窗口就提前开了，11:00 重置，上午中间就有新的一轮，下午还能再来一轮。

`warmup/` 是一个 macOS 的 launchd 定时任务，在你设好的时间给每个 CLI 发一句 `Reply with the single word OK.`。它只在你自己的 Mac 上跑，用的是你已经登录好的 CLI，不往任何自己的服务器发东西，也不保存任何凭据。

```bash
cd warmup
zsh install.sh "06:00 11:10 16:20 21:30" "claude codex"   # 本地时间，以及要预热的工具
tail ~/Library/Logs/quota-warmup.log
zsh uninstall.sh
```

它不会给你多出额度，只是改变窗口重置的时间。每次预热只花一句很短的话（Claude 用 Haiku，Codex 用低强度）。到点时 Mac 得是醒着的；任务运行期间会用 `caffeinate` 让它保持清醒。

## 2. 额度记录：看看用得有多快

一个 Claude Code 插件，每轮对话结束后把 5 小时和每周的用量追加到一个 CSV 表格里：[Tsibec-claude-mods](https://github.com/czynk5tcn2-afk/Tsibec-claude-mods)。

## 3. 帮你盯额度的桌宠

一个很小的 macOS 桌面小伙伴，显示当前窗口还剩多少：[Tsibec-desk-pet](https://github.com/czynk5tcn2-afk/Tsibec-desk-pet)。

## 许可证

MIT
