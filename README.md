# Celes demo

A small paper-trading simulator that shows how automated trading decisions, risk limits and costs work. Every company and price is invented, and it cannot place real orders.

## The problem

Learners need a safe, repeatable way to see how automated trading decisions, costs and risk limits work.

## Features

It scans invented shares, applies a 20/50-day moving-average rule, checks risk limits, places paper orders and tracks the portfolio. It also shows margin interest, mutual fund SIP returns and market trends. It cannot place real orders.

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10+, standard library only |
| Frontend | HTML, CSS, JavaScript, TradingView Lightweight Charts |
| Testing | unittest, 6 tests |

## How it works

1. The engine creates the same sample market on every run.
2. After each trading day it scans every share for a crossover of the 20-day and 50-day averages.
3. Each signal must pass the position, sector and cash limits. Skipped signals are logged with the reason.
4. Approved orders fill at the next day's opening price, with charges included.
5. A position is sold when the trend ends or the price falls 10% from its peak.

## Design decisions

- **No use of future prices.** A signal uses today's close and fills at the next day's open. A test changes future prices and checks that past orders stay the same.
- **Risk checks come before orders.** Limits are six positions and two per sector. Pausing stops buys but never stops exits.

## Run locally

You need Python 3.10 or later. There is nothing to install.

```sh
python server.py
```

Open `http://127.0.0.1:8099`. On Windows you can double-click `start_demo.bat` instead. It works offline.

## Folder structure

| Path | Contents |
|---|---|
| `engine/data.py` | Creates the same sample market every time |
| `engine/delivery.py` | Scan, signal, risk check, order and exit |
| `engine/mtf.py` | Margin loan, interest and margin-call price |
| `engine/funds.py` | SIP units and annual return |
| `engine/market.py` | Trend, sectors and movers |
| `server.py` | API and web server |
| `web/` | Web interface |

## Main API routes

| Route | Purpose |
|---|---|
| `GET /api/state` | Portfolio, orders and log |
| `GET /api/stock/<name>` | One share |
| `GET /api/mtf` | Margin calculation |
| `POST /api/next, POST /api/month` | Move forward 1 or 21 trading days |
| `POST /api/pause` | Pause or resume new buys |
| `POST /api/reset` | Start again |

## Tests

```sh
python -m unittest discover -s tests -t .
```

The 6 tests check position limits, the pause switch, cash totals, margin and return calculations, and that future prices never change past orders.

## Current limits

The prices are invented and the rule is a textbook example, so results say nothing about real profit.

## More information

- [PROJECT_REPORT.md](PROJECT_REPORT.md)

Charts use TradingView Lightweight Charts (Apache 2.0).
