# DeepSeek Cost Monitor

> A lightweight **Windows** desktop widget that monitors your DeepSeek API spending in real time — no browser, no dashboard, just a clean floating panel.

[![platform](https://img.shields.io/badge/platform-Windows%20only-blue)](https://github.com/guanxingxing/deepseek-cost-monitor)
[![python](https://img.shields.io/badge/python-3.12-green)](https://python.org)
[![license](https://img.shields.io/badge/license-MIT-orange)](LICENSE)
[![stars](https://img.shields.io/github/stars/guanxingxing/deepseek-cost-monitor?style=social)](https://github.com/guanxingxing/deepseek-cost-monitor)

---

## Why?

DeepSeek's web dashboard requires you to **log in, navigate, and wait** just to check your balance. If you're calling the API heavily (autonomous agents, batch processing, chatbots), costs can creep up silently.

This widget sits **always-on-top** on your desktop, polls your balance every 5 minutes, and shows you at a glance:
- How much credit you have left
- How much you've spent **today**
- Whether you're over budget (turns red)
- A 7-day spending trend

> *"Just like a stock ticker, but for your API bill."*

---

## Features

- **Always-on-top** — floating, draggable, sits at your desktop edge
- **Real-time balance** — polls the DeepSeek `GET /user/balance` API every 5 minutes
- **Daily spend tracking** — today's cost = first snapshot of the day minus current balance
- **Budget alert** — progress bar and amounts turn red when you exceed your daily threshold
- **7-day trend chart** — mini line chart of the last week's spending
- **Adaptive layout** — drag the bottom edge to resize; collapses to compact mode
- **Adjustable opacity** — 20%–100%, persists across restarts
- **Multiple API keys** — store all your keys; the widget cycles to the first working one
- **System tray** — minimize to tray; double-click to restore; right-click to quit
- **Persistent** — all data lives in SQLite under `%APPDATA%`, survives updates

---

## Quick Start

1. Download `DeepSeekCostMonitor.zip` from [Releases](https://github.com/guanxingxing/deepseek-cost-monitor/releases)
2. Unzip anywhere and double-click `DeepSeekCostMonitor.exe`
3. Enter your DeepSeek API Key on first launch
4. The widget appears on the right side of your screen

> **Get your API key** at [platform.deepseek.com](https://platform.deepseek.com) → API Keys → Create new key

---

## Screenshots

<!-- Replace with actual screenshots before publishing! -->

```
┌──────────────────────────┐
│ DEEPSEEK MONITOR      ⚙ ✕│
│                          │
│         ¥ 52.38          │  ← current balance
│                          │
│   今日已花    ¥ 3.42     │  ← today's spend
│   ▓▓▓▓▓▓▓▓▓▓░░░░░  68%  │  ← budget progress bar
│   日预算        ¥ 5.00   │
│                          │
│  ╱╲    ╱╲               │
│ ╱  ╲  ╱  ╲  ╱╲   ╱╲    │  ← 7-day trend
│╱    ╲╱    ╲╱  ╲_╱  ╲    │
│  一  二  三 四 五 六 日 │
│                          │
│     更新于 10:32:05      │
└──────────────────────────┘
```

*Tip: record a 10-second GIF showing: balance updating, budget turning red, window collapsing — this is the most effective conversion driver for GitHub stars.*

---

## Settings

Click the ⚙ button to configure:

| Setting | Description | Default |
|---------|-------------|---------|
| **API Keys** | One per line; the first valid key is used for queries | *(none)* |
| **Daily Budget** | Alert threshold (CNY); progress bar fills to 100% | ¥10.00 |
| **Opacity** | Window transparency | 70% |

---

## How It Works

```
 DeepSeek API                     Widget                     SQLite
 ─────────────                    ──────                     ──────
 GET /user/balance ──────────→   fetch_balance()  ───→  balance_snapshots
 (every 5 min)                   save_snapshot()           │
                                                           │
                        today_spend = first_balance ───────┘
                                    - current_balance
```

The widget calls the official [DeepSeek Balance API](https://api-docs.deepseek.com/api/get-user-balance) every 5 minutes, stores each balance point in a local SQLite database, and derives your daily spend from the difference between the first and latest snapshots of the day.

All currency is native **CNY** — no exchange rate needed.

---

## Architecture

```
main.py                 # Entry point, first-run dialog, window creation
├── core/
│   ├── balance_api.py  # API client (fetch, retry, parse)
│   ├── storage.py      # SQLite persistence layer
│   └── cost_calc.py    # Daily spend / trend calculations
├── widgets/
│   ├── floating_window.py  # Main window, MiniChart, tray icon
│   ├── dialogs.py          # Unified config dialog (first-run + settings)
│   └── styles.py           # Dark theme QSS stylesheets
```

- `core/` has **zero UI dependencies** — testable independently
- `widgets/` handles all Qt rendering and user interaction
- Data flows one way: API → SQLite → calculation → UI

---

## Build from Source

```bash
git clone https://github.com/guanxingxing/deepseek-cost-monitor.git
cd deepseek-cost-monitor
pip install -r requirements.txt

# Run in development
py -3.12 main.py

# Build standalone .exe
py -3.12 -m PyInstaller --noconsole --name "DeepSeekCostMonitor" ^
  --add-data "core;core" --add-data "widgets;widgets" ^
  --hidden-import core.cost_calc --hidden-import core.balance_api ^
  --hidden-import core.storage --hidden-import widgets.floating_window ^
  --hidden-import widgets.styles --hidden-import widgets.dialogs main.py
```

Alternatively, use the provided `DeepSeekCostMonitor.spec`:

```bash
py -3.12 -m PyInstaller DeepSeekCostMonitor.spec
```

---

## Tech Stack

| Component | Tech |
|-----------|------|
| Language | Python 3.12 |
| UI | PyQt6 |
| Storage | SQLite |
| HTTP | `requests` |
| Packaging | PyInstaller |

---

## FAQ

**Q: Does this work on macOS / Linux?**
No — it's Windows-only. It relies on PyQt6's `FramelessWindowHint` + system tray behavior specific to Windows. PRs for cross-platform support are welcome.

**Q: Will it consume a lot of API quota?**
No. It calls `GET /user/balance` once every 5 minutes — that's 288 requests per day. This endpoint is free and un-metered.

**Q: What if I top up my balance mid-day?**
Today's spend will show `max(0, first_balance - current_balance)`, so a top-up resets the counter for the rest of the day.

**Q: Can I monitor multiple DeepSeek accounts?**
You'd need to run a separate instance for each account. The widget currently only stores one set of API keys.

---

## Contributing

Issues and pull requests are welcome! Areas where help is especially appreciated:

- Cross-platform (macOS / Linux) support
- Multi-account monitoring
- Export / CSV download of spending data
- Animated tray icon that shows spend percentage

Please open an issue before starting on a large PR.

---

## License

MIT — use it, fork it, ship it.

---

<p align="center">
  <sub>If this widget saves you from an unexpected bill, consider starring the repo ⭐</sub>
</p>
