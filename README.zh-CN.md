# Tsibec-quota-tools

[English](README.md)

几个对付 AI 5 小时额度（Claude Code、Codex）的小工具：在合适的时间开窗口，记下额度用得有多快，干活时顺手盯着还剩多少。

## 1. 预热：把重置挪到一天中间

![不预热时 5 小时窗口在 14:00、19:00 重置；6:00 先发一句很短的话，重置就挪到 11:00、16:00、21:00](docs/warmup-zh.png)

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

`quota-log/` 是一个 Claude Code 插件（原来放在 Tsibec-claude-mods）。输入框上方一条状态栏：左边是 Clawd 小宠物（改自 [Revono/clawd-pet](https://github.com/Revono/clawd-pet)，MIT），右边是上下文「天气」、本轮和整场的 token、缓存命中率和花费估算。`/quota-log` 打开逐轮用量面板，5 小时和每周额度的变化会追加到 `~/.claude/quota-log.csv`。

安装：从 [Releases](https://github.com/czynk5tcn2-afk/Tsibec-quota-tools/releases/latest) 下载 `quota-log.zip`，在 Claude 桌面版打开 **Customize > Plugins** 上传，再开一个新对话。自己打包：

```bash
cd quota-log && zip -r ../quota-log.zip . -x 'hooks/__pycache__/*'
python3 -m unittest discover -s quota-log/hooks -p 'test_*.py'   # 在仓库根目录跑测试
```

## 3. 帮你盯额度的桌宠

一个很小的 macOS 桌面小伙伴，显示当前窗口还剩多少：[Tsibec-desk-pet](https://github.com/czynk5tcn2-afk/Tsibec-desk-pet)。

## 许可证

MIT
