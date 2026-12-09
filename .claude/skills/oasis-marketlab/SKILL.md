---
name: oasis-marketlab
description: Analyse the Indian (NSE) market using the user's local Oasis MarketLab dashboard. Use when the user asks for a market brief or "how is the market", sector rotation or "which sectors are leading", a check on a specific stock (NSE symbol like RELIANCE), swing signals / forming setups / "what's on the radar", or breadth and strongest/weakest F&O stocks. Also use when they mention MarketLab, Smart Money, Sector Map or Swing Lab.
---

# Oasis MarketLab analyst

Reads the user's **local** Oasis MarketLab app (default `http://localhost:8810`) and turns it into a short, honest briefing. Read-only: this skill never places orders and never touches broker credentials.

## 1. Make sure it is running

```bash
python3 -I <skill_dir>/scripts/mlab.py status
```

If it says "not reachable", start the app (it lives in the user's `oasis-market-lab` repo; locally `market-lab-dl/`):

```bash
cd <repo> && (nohup .venv/bin/python -u app.py > /tmp/oasis-marketlab.log 2>&1 &)
```

Wait about 10 s, then re-check. If `ready` is false the first-time install has not finished: tell the user to run `bash install.sh` (10-20 min) and stop.

## 2. Pull a digest, do not curl raw JSON

The raw endpoints return hundreds of KB. Always use the helper; it prints a compact summary.

| Question | Command |
|---|---|
| Market brief, breadth, strongest/weakest | `mlab.py market` |
| Sector rotation | `mlab.py sectors [today\|w1\|m1\|m3]` (w1 = 1 week, m1 = 1 month, m3 = 3 months) |
| One sector | `mlab.py sector "IT" [range]` |
| One stock | `mlab.py stock RELIANCE` |
| Swing signals / radar | `mlab.py swing` |

Set `MARKETLAB_URL` if the app is on another host or port. For anything the helper does not cover, call the endpoint with `curl` and pipe through `python3 -I -c` to pick out only the fields you need. Useful endpoints: `/api/sm/live`, `/api/horizon`, `/api/sector`, `/api/stock`, `/api/research?sym=`, `/api/lab/swing`, `/api/search?q=`.

## 3. How to write the answer

- **Lead with the one-line read** (e.g. "Broad risk-on: 121 of 218 F&O stocks up, Cap Markets and FMCG leading"), then 3-6 bullets of evidence with numbers from the digest.
- **State data freshness.** Free-data mode is delayed (Sensex can be ~15 min late; some quotes a minute or more). Say "as of <time>" using the digest's timestamp. Outside 09:15-15:30 IST on a trading day, say the market is closed and the numbers are the last session. Check NSE holidays before calling anything "broken".
- **Separate fact from inference.** Percentages and ranks are data; "rotation into defensives" is your reading, so say so.
- **Swing Lab honesty.** The backtest has many strategies and 600k+ simulated trades. If `robust` is empty, say that no strategy has passed the robustness screen and present signals as "setups the rules flag", never as recommendations. Report stop/target/risk % as the rules define them, and mention costs are modelled (about 0.34% per trade).
- **No investment advice.** Do not say "buy" or "sell" or give position sizes. Frame as observations and what to watch ("trigger 1355.95, 0.2% away; the rules would invalidate below 1274.85"). Add a single short reminder that this is educational and not advice only when the user is clearly about to act on a setup.
- **Compare, don't dump.** Keep a stock check to: price/trend vs 50-DMA and 52w high, relative strength vs its sector, volume vs normal, delivery %, and the top 1-2 news items.
- If the user wants this tied to their own Oasis trading bots, say clearly that MarketLab is a separate research tool; it does not read bot state or positions.

## 4. Limits

- Equity and index data only; no option chains, no Bank Nifty option premiums.
- Prices come from Yahoo/NSE (delayed) unless the user switched Live prices to their own broker feed.
- Paths, field names and ranges come from the app version in the repo; if a command errors with a KeyError or empty data, inspect the raw endpoint once, then fix `scripts/mlab.py` rather than guessing.
