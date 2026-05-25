# DeepSeek Cost Monitor

A lightweight Windows desktop widget that monitors your DeepSeek API spending in real time.

![demo](https://img.shields.io/badge/platform-Windows-blue)
![python](https://img.shields.io/badge/python-3.12-green)
![license](https://img.shields.io/badge/license-MIT-orange)

---

## Features

- **Floating widget** — always-on-top, draggable, sits on your desktop edge
- **Real-time balance** — polls DeepSeek API every 5 minutes
- **Daily spend tracking** — calculates how much you've spent today
- **Budget alert** — turns red when you exceed your daily budget
- **7-day trend chart** — visual spending history
- **Auto-collapse** — shrinks to compact mode when mouse leaves (configurable)
- **Adjustable opacity** — 20% to 100%
- **Multiple API keys** — store all your keys in one place
- **System tray** — minimize to tray, double-click to restore
- **Persistent** — data saved in `%APPDATA%`, survives updates

## Quick Start

1. Download the latest `DeepSeekCostMonitor.zip` from [Releases](https://github.com/YOUR_USERNAME/deepseek-cost-monitor/releases)
2. Unzip and run `DeepSeekCostMonitor.exe`
3. Enter your DeepSeek API Key on first launch
4. Done — the widget appears on the right side of your screen

> Get your API Key at [platform.deepseek.com](https://platform.deepseek.com) → API Keys → Create new key

## Screenshot

```
┌──────────────────────┐
│ DEEPSEEK MONITOR ⚙✕ │
│                      │
│    ¥52.38            │  ← current balance
│    ──────────        │
│    今日已花 ¥3.42    │  ← today's spend
│                      │
│    ▓▓▓▓▓▓▓▓░░░ 68%  │  ← budget progress
│                      │
│    ╱╲  ╱╲  ╱╲  ╱╲   │  ← 7-day trend
│   ╱  ╲╱  ╲╱  ╲╱  ╲   │
│                      │
│    更新于 10:32:05   │
└──────────────────────┘
```

## Settings

Click the ⚙ button to configure:

| Setting | Description |
|---------|-------------|
| API Keys | One per line, only the first is used for balance queries |
| Daily Budget | Alert threshold in CNY (default: ¥10) |
| Opacity | Window transparency (20%–100%) |
| Auto-collapse | Shrink to compact view when mouse leaves |

## How It Works

```
DeepSeek API ──GET /user/balance──→ Widget (every 5 min)
                                          │
                                    SQLite snapshot
                                          │
                                    Today's spend = first_balance - current_balance
```

The widget calls the [DeepSeek balance API](https://api-docs.deepseek.com/api/get-user-balance) every 5 minutes, stores the balance in a local SQLite database, and calculates your daily spend from the difference.

Currency is native **CNY** — no exchange rate needed.

## Build from Source

```bash
git clone https://github.com/YOUR_USERNAME/deepseek-cost-monitor.git
cd deepseek-cost-monitor
pip install -r requirements.txt

# Run in development
py -3.12 main.py

# Build executable
py -3.12 -m PyInstaller --noconsole --name "DeepSeekCostMonitor" ^
  --add-data "core;core" --add-data "widgets;widgets" ^
  --hidden-import core.cost_calc --hidden-import core.balance_api ^
  --hidden-import core.storage --hidden-import widgets.floating_window ^
  --hidden-import widgets.styles main.py
```

## Tech Stack

- **Python 3.12** — core logic
- **PyQt6** — desktop UI framework
- **SQLite** — local data persistence
- **Requests** — HTTP client for DeepSeek API
- **PyInstaller** — executable packaging

## License

MIT
