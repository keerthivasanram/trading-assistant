# Celes demo

**[Project report · Celes · Paper-trading simulator](PROJECT_REPORT.md)**

A small paper-trading app that shows delivery automation, MTF tracking, mutual fund SIPs and market analysis. Every company, fund and price is invented, and it cannot place real orders.

## Run

Needs Python 3.10 or later and nothing else. Double-click `start_demo.bat`, or run `python server.py` and open http://127.0.0.1:8099. It works offline.

## How it is built

| Part | Job |
|---|---|
| `engine/data.py` | Builds the same sample market on every run |
| `engine/delivery.py` | Scan, signal, risk check, paper order, exit |
| `engine/mtf.py` | Loan, daily interest, margin-call price |
| `engine/funds.py` | SIP units and XIRR |
| `engine/market.py` | Trend, breadth, sectors, movers |
| `server.py` | JSON API and static files |
| `web/` | Plain JavaScript front end |

## Design choices

- **No look-ahead:** signals use the day's close and fill at the next day's open. A test changes future prices and checks that past orders stay the same.
- **Risk checks come before orders:** position, sector and cash limits, plus a pause switch that stops buys but never exits.
- **Every decision is logged,** including the signals that were skipped and why.
- **Charges and interest are included** in results. Rates are approximate samples.

The 20/50-day crossover is a textbook rule used to show the automation. It is not a claim of profit.

## Test

`python -m unittest discover -s tests -t .`

Charts use TradingView Lightweight Charts (Apache 2.0).
