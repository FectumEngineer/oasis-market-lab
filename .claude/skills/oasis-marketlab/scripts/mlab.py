#!/usr/bin/env python3
"""Compact digests from the local Oasis MarketLab API, so Claude reads a few dozen lines, not megabytes of JSON.

    python3 -I mlab.py status
    python3 -I mlab.py market                 # indices, breadth, top/bottom stocks, sector moves
    python3 -I mlab.py sectors [today|w1|m1|m3]   # w1=1 week, m1=1 month, m3=3 months
    python3 -I mlab.py sector "IT" [range]
    python3 -I mlab.py stock RELIANCE
    python3 -I mlab.py swing                  # backtest health + live signals / forming setups
Read-only. Base URL: env MARKETLAB_URL (default http://localhost:8810)."""
import json
import os
import sys
import urllib.parse
import urllib.request

RANGES = ("today", "w1", "m1", "m3")
BASE = os.environ.get("MARKETLAB_URL", "http://localhost:8810").rstrip("/")


def get(path, **q):
    url = BASE + path + ("?" + urllib.parse.urlencode(q) if q else "")
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return json.load(r)
    except Exception as e:
        sys.exit(f"Oasis MarketLab not reachable at {BASE} ({str(e)[:80]}). Start it with ./run.sh in the repo.")


def check_range(rng):
    if rng not in RANGES:
        sys.exit(f"range must be one of {RANGES} (w1=1 week, m1=1 month, m3=3 months), got {rng!r}")


def f(x, nd=2, sign=True):
    if x is None:
        return "-"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def status():
    d = get("/api/status")
    print(f"ready={d.get('ready')} time={d.get('time')} stocks_classified={d.get('classified')} history={d.get('history')} progress={d.get('progress')!r}")


def market():
    d = get("/api/sm/live", paths="0")
    print(f"As of {d.get('time')} | market: {d.get('market')} | feed errors: {d.get('errors')}")
    for k, v in (d.get("indices") or {}).items():
        late = f" (data {v['delay']}s old)" if v.get("delay") else ""
        st = ((v.get("read") or {}).get("struct") or {})
        struct = f"  structure: {st['type']} {st['dir']} at {st['time']}" if st else ""
        print(f"  {k:<10} {v.get('ltp')}  {f(v.get('pct'))}% day  {f(v.get('from_open'))}% from open{late}{struct}")
    st = [s for s in d.get("stocks", []) if s.get("pct") is not None]
    up = sum(1 for s in st if s["pct"] > 0)
    print(f"Breadth (F&O stocks): {up} up / {len(st) - up} down of {len(st)}")
    st.sort(key=lambda s: s["pct"], reverse=True)
    print("Strongest:", ", ".join(f"{s['sym']} {f(s['pct'])}%" for s in st[:8]))
    print("Weakest:  ", ", ".join(f"{s['sym']} {f(s['pct'])}%" for s in st[-8:][::-1]))
    sec = sorted(d.get("sectors", []), key=lambda s: s.get("pct", 0), reverse=True)
    print("Sectors:", "; ".join(f"{s['name']} {f(s.get('pct'))}% ({s.get('up')}/{s.get('n')} up)" for s in sec[:5]), "...",
          "; ".join(f"{s['name']} {f(s.get('pct'))}%" for s in sec[-4:]))


def sectors(rng="today"):
    check_range(rng)
    d = get("/api/horizon", range=rng)
    n = d.get("nifty") or {}
    print(f"Range {d.get('range')} | NIFTY {n}")
    rows = sorted(d.get("sectors", []), key=lambda s: s.get("v", 0), reverse=True)
    print("Sector vs NIFTY (v = relative move %, rank now vs at open):")
    for s in rows:
        print(f"  {s['name']:<26} v {f(s.get('v'))}  rank {s.get('rank')} (open {s.get('rank_open')})  stocks {s.get('n')}  [{s.get('group')}]")
    for t in (d.get("themes") or [])[:6]:
        print(f"  theme {t['name']}: {t['beat']}/{t['n']} beat NIFTY, {f(t.get('pct'))}%")


def sector(name, rng="today"):
    check_range(rng)
    d = get("/api/sector", name=name, range=rng)
    print(f"{d.get('name')} ({d.get('group')}) rank {d.get('rank')} (open {d.get('rank_open')}), {d.get('n')} stocks, middle stock {f(d.get('middle'))}%")
    for key in ("movers", "laggards"):
        print(key + ":", ", ".join(f"{x['sym']} {f(x.get('pct'))}% (1m {f(x.get('m1'))}%)" for x in d.get(key) or []))
    for n in (d.get("news") or [])[:5]:
        print("  news:", n if isinstance(n, str) else n.get("title", n))


def stock(sym):
    d = get("/api/stock", sym=sym)
    r = d.get("row") or {}
    print(f"{r.get('sym')} {r.get('name')} | {r.get('basic')} / {r.get('group')}")
    print(f"  LTP {r.get('ltp')} ({f(r.get('pct'))}% day, 1w {f(r.get('w1'))}%, 1m {f(r.get('m1'))}%, 3m {f(r.get('m3'))}%)")
    print(f"  52w high {r.get('high52')} | 50-DMA {r.get('dma50')} | above 50-DMA: {r.get('above50')} | near high: {r.get('near_high')}")
    v = d.get("volume") or {}
    print(f"  volume today {v.get('today')} vs normal {v.get('normal')} (x{v.get('ratio')}) | delivery {d.get('delivery')}%")
    print("  sector:", d.get("sector"), "| rank:", d.get("rank"))
    print("  peers:", ", ".join(f"{x['sym']} {f(x.get('pct'))}%" for x in d.get("peers") or []))
    for n in (d.get("news") or [])[:5]:
        print("  news:", n if isinstance(n, str) else n.get("title", n))


def swing():
    d = get("/api/lab/swing")
    print(f"Backtest built {d.get('built')}: {d.get('trades'):,} simulated trades, {d.get('stocks')} stocks, cost {d.get('cost_pct')}% per trade")
    robust = d.get("robust") or []
    print(f"Strategies passing the robustness screen: {len(robust)}  {'-> ' + ', '.join(map(str, robust)) if robust else '(NONE: treat every signal below as unproven)'}")
    live = d.get("live") or {}
    print(f"Market regime: {'up' if live.get('mkt_up') else 'down'} (NIFTY {live.get('nifty')} vs 200d {live.get('nifty_200')})")
    print(f"Signals today: {len(live.get('signals') or [])} | open: {len(live.get('open') or [])} | forming: {len(live.get('forming') or [])}")
    for s in (live.get("signals") or [])[:10]:
        print(f"  SIGNAL {s['sym']} entry {s['p_in']} stop {s['stop']} target {s['target']} rs63 {s.get('rs63')}")
    for s in (live.get("forming") or [])[:10]:
        print(f"  FORMING {s['sym']} trigger {s['trigger']} ({s['dist_pct']}% away) stop {s['stop']} risk {s['risk_pct']}%")
    o = live.get("open") or []
    if o:
        r = [x.get("R", 0) for x in o]
        print(f"  open positions: {len(o)}, avg R {sum(r) / len(r):+.2f}, winners {sum(1 for x in r if x > 0)}")


CMDS = {"status": status, "market": market, "sectors": sectors, "sector": sector, "stock": stock, "swing": swing}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        sys.exit(__doc__)
    fn, args = CMDS[sys.argv[1]], sys.argv[2:]
    if not (fn.__code__.co_argcount - len(fn.__defaults__ or ()) <= len(args) <= fn.__code__.co_argcount):
        sys.exit(__doc__)
    fn(*args)
