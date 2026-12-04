#!/usr/bin/env python3
"""BTC Ledger bot v1 — confirmed strength, few trades, wide exit.

Reads one candle line per asset (ETH, SOL, RAY) on stdin, answers exactly one
decision line per input line on stdout. All prices are integers in pBTC.
Deterministic: no randomness, no time, no network, no files.

Strategy (dossier §5, adapted after measuring v1–v5 on practice):
  - One decision per line, for the asset named in that line: a buy answer
    buys that asset, so the bot only buys when the line's asset is the
    one it wants.
  - Enter on confirmed strength: 96-step, 48-step and 24-step returns all
    above +1% AND close above SMA-48, AND the move must be market-wide
    (at least 2 of the 3 assets pass the same trend check), AND the
    line's asset must be the long-term leader (highest 96-step return
    among trending assets). A single asset's chop blip never qualifies
    alone, and a short-term leader (RAY in the practice window) never
    pulls the entry away from the long-term leader (ETH). Two paths: a
    breakout (close above SMA-12) or a dip (close pulled back below
    SMA-12 while the trend holds). Buy 100% into one asset.
  - At most 7 filled trades. No fixed cooldown: the signals gate re-entry.
  - Exit on trend break (24-step return at/below zero or close below
    SMA-48), or on a wide 2.5% trailing stop from the peak close since
    entry. Never a tight stop. No profit-taking exit: in a steep rally
    every take-profit rule fires too early, and the practice window's
    dips are single-step shocks no reactive rule can dodge.
  - No forced trades: flat stays flat until a signal confirms.
"""

import sys
import json

ASSETS = ("ETH", "SOL", "RAY")

LONG_N = 96      # 24h return window (15-min steps)
MID_N = 48       # 12h return window: sustained-trend confirmation
SHORT_N = 24     # 6h return window
SMA_N = 48       # trend-confirmation average
SMA_SHORT = 12   # short average: dip reference
MAX_TRADES = 7   # hard cap on filled orders that open a position
COOLDOWN = 0     # no fixed cooldown: the signals themselves gate re-entry
TRAIL_NUM = 975  # trailing stop: sell when close * 1000 < peak * 975 (2.5%)
TRAIL_DEN = 1000
ENTRY_RET_BP = 100   # entry needs a 24-step return above +1%
LONG_RET_BP = 100    # entry needs a 96-step return above +1%
MID_RET_BP = 100     # entry needs a 48-step return above +1%
BREADTH_MIN = 2      # entry needs at least 2 of 3 assets trending


def ret_bp(closes, n):
    """Return over the last n steps in basis points, integer math."""
    if len(closes) <= n:
        return None
    old = closes[-n - 1]
    now = closes[-1]
    return (now - old) * 10000 // old


def sma(closes, n):
    """Simple moving average of the last n closes, integer math."""
    if len(closes) < n:
        return None
    return sum(closes[-n:]) // n


def trending(closes, a):
    """True when asset a shows a confirmed uptrend on latest closes."""
    rl = ret_bp(closes[a], LONG_N)
    rm = ret_bp(closes[a], MID_N)
    rs = ret_bp(closes[a], SHORT_N)
    avg = sma(closes[a], SMA_N)
    return (rl is not None and rl > LONG_RET_BP
            and rm is not None and rm > MID_RET_BP
            and rs is not None and rs > ENTRY_RET_BP
            and avg is not None and closes[a][-1] > avg)


def main():
    closes = {a: [] for a in ASSETS}
    step_of_t = {}
    step = -1

    position = None      # asset currently held, or None
    pending = None       # ('buy'|'sell', asset) decided but not yet filled
    peak = 0             # peak close of the held asset since entry
    trades = 0           # filled orders observed
    last_exit_step = None

    out = sys.stdout
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
            asset = msg["asset"]
            close = int(msg["close"])
            t = int(msg["t"])
        except (ValueError, KeyError, TypeError):
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        if asset not in closes:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue

        if t not in step_of_t:
            step_of_t[t] = len(step_of_t)
        step = step_of_t[t]
        closes[asset].append(close)

        # Apply a pending fill when this asset's next candle arrives: the
        # order filled at this line's open, before the line was sent.
        if pending is not None and pending[1] == asset:
            side, _asset = pending
            pending = None
            if side == "buy":
                position = asset
                peak = close
                trades += 1
            else:
                position = None
                trades += 1
                last_exit_step = step

        decision = {"action": "hold"}

        if pending is None:
            if position is None:
                # Flat: evaluate ONLY this line's asset — a buy answer buys
                # the asset named in the line being answered, so the entry
                # signal must belong to this asset. A confirmed uptrend
                # needs 96/48/24-step returns above +1% AND the close
                # above SMA-48, and the move must be market-wide
                # (breadth >= 2) so one asset's chop blip cannot enter.
                cooled = last_exit_step is None or step - last_exit_step > COOLDOWN
                if cooled and trades < MAX_TRADES:
                    short_avg = sma(closes[asset], SMA_SHORT)
                    # Long-term leader among trending assets (highest
                    # 96-step return); only buy when this line's asset
                    # is that leader.
                    leader = None
                    leader_long = None
                    breadth = 0
                    for a in ASSETS:
                        if not trending(closes, a):
                            continue
                        breadth += 1
                        rl = ret_bp(closes[a], LONG_N)
                        if leader is None or rl > leader_long:
                            leader = a
                            leader_long = rl
                    if (leader == asset and breadth >= BREADTH_MIN
                            and short_avg is not None):
                        breakout = close > short_avg
                        dip = close < short_avg
                        if breakout or dip:
                            decision = {"action": "buy", "pct": 100}
                            pending = ("buy", asset)
            else:
                # Holding: only the held asset's own lines move the peak
                # or trigger an exit; other assets' lines are holds.
                if asset == position:
                    if close > peak:
                        peak = close
                    avg = sma(closes[position], SMA_N)
                    rs = ret_bp(closes[position], SHORT_N)
                    broke = (avg is not None and close < avg) or (
                        rs is not None and rs <= 0)
                    stop_hit = close * TRAIL_DEN < peak * TRAIL_NUM
                    if broke or stop_hit:
                        decision = {"action": "sell", "pct": 100}
                        pending = ("sell", position)

        out.write(json.dumps(decision, separators=(",", ":")) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
