# Tsibec-quota-tools

[中文](README.zh-CN.md)

Small tools for living with 5-hour AI usage limits (Claude Code, Codex): start the window when it suits you, log how fast you burn through it, and keep an eye on it while you work.

## 1. Warmup: move the reset to the middle of your day

![Without warmup the 5-hour window resets at 14:00 and 19:00; a tiny prompt at 6:00 moves the resets to 11:00, 16:00 and 21:00](docs/warmup-en.png)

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

`quota-log/` is a Claude Code plugin (it used to live in Tsibec-claude-mods). In the bar above the input box it shows the Clawd pet on the left (adapted from [Revono/clawd-pet](https://github.com/Revono/clawd-pet), MIT) and, on the right, context "weather", session and last-turn tokens, cache hit rate and an estimated cost. `/quota-log` opens a per-turn usage panel, and every change in your 5-hour and weekly usage is appended to `~/.claude/quota-log.csv`.

Install: download `quota-log.zip` from [Releases](https://github.com/czynk5tcn2-afk/Tsibec-quota-tools/releases/latest), then in Claude Desktop open **Customize > Plugins**, upload it and start a new conversation. To build the zip yourself:

```bash
cd quota-log && zip -r ../quota-log.zip . -x 'hooks/__pycache__/*'
python3 -m unittest discover -s quota-log/hooks -p 'test_*.py'   # tests, from the repo root
```

## 3. A desk pet that watches it for you

A tiny macOS desk companion that shows how much of the window is left: [Tsibec-desk-pet](https://github.com/czynk5tcn2-afk/Tsibec-desk-pet).

## License

MIT
