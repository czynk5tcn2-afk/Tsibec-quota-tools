# Tsibec-quota-tools

Small tools for living with 5-hour AI usage limits (Claude Code, Codex): start the window when it suits you, log how fast you burn through it, and keep an eye on it while you work.

中文：管好你的 AI 额度。定时开 5 小时窗口，让重置落在干活中间；把额度记成表；桌宠帮你盯着。

## 1. Warmup: move the reset to the middle of your day

A 5-hour window starts with your first message. If that is 9:00, the reset lands at 14:00, often right when you run out. Sending one tiny prompt at 6:00 starts the window early, so it resets at 11:00, mid-morning, and you get a fresh one for the afternoon.

`warmup/` is a launchd job for macOS that sends `Reply with the single word OK.` to each CLI at the times you choose. It runs on your own Mac with the CLIs you are already signed in to, sends nothing to any server of its own and stores no credentials.

```bash
cd warmup
zsh install.sh "06:00 11:10 16:20 21:30" "claude codex"   # local times, tools to warm up
tail ~/Library/Logs/quota-warmup.log
zsh uninstall.sh
```

It does not give you more usage, it only moves when the window resets. Each warmup costs one very short prompt (Claude on Haiku, Codex on low effort). The Mac has to be awake at those times; `caffeinate` keeps it awake while the job runs.

## 2. Quota Log: see how fast you burn through it

A Claude Code plugin that appends your 5-hour and weekly usage to a CSV after each turn: [Tsibec-claude-mods](https://github.com/czynk5tcn2-afk/Tsibec-claude-mods).

## 3. A desk pet that watches it for you

A tiny macOS desk companion that shows how much of the window is left: [Tsibec-desk-pet](https://github.com/czynk5tcn2-afk/Tsibec-desk-pet).

## License

MIT
