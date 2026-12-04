# BTC Ledger Bot — Strategy

Entry for the make.fun bounty "BTC Ledger: Trade 14 Assets, Keep the Most
BTC" (`u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4`).

The bot starts with 1 BTC of paper money, reads one 15-minute candle per
asset (ETH, SOL, RAY, quoted in BTC) per line on stdin, and answers exactly
one decision per line: `hold`, `buy 100`, or `sell 100`.

## Rules

**Entry — buy 100% into one asset, only when all of these hold:**

1. The asset's 96-step (24h), 48-step (12h) and 24-step (6h) BTC-quoted
   returns are all above +1%, and its latest close sits above its SMA-48.
   That is a confirmed uptrend, not a one-step blip.
2. The move is market-wide: at least 2 of the 3 assets pass the same
   trend check (breadth). A single asset's chop blip never qualifies
   alone.
3. The line's asset is the long-term leader: the highest 96-step return
   among the trending assets. A short-term leader (the most volatile
   asset) never pulls the entry away from the long-term leader.
4. The close is either above its SMA-12 (breakout) or below it (dip
   while the trend holds).

**Exit — sell 100% when either fires:**

- Trend break: the 24-step return falls to zero or below, or the close
  falls below SMA-48.
- Wide trailing stop: the close falls more than 2.5% below the peak
  close since entry. Never a tight stop — a 1% stop was measured to turn
  a buy-and-hold ETH score of 1.0689 into 0.9786.

**Limits:** at most 7 filled trades in the 288-step window. No fixed
cooldown — the signals themselves gate re-entry. No forced trades: flat
stays flat until a signal confirms. At least one filled trade is
required, or the entry takes no prize.

## Implementation notes

- Fully deterministic: integer (BigInt-free, plain int) arithmetic only,
  no randomness, no time, no network, no file reads.
- One decision per line, for the asset named in that line — a buy answer
  buys that asset, so the bot only buys when the line's asset is the
  leader it wants.
- A pending order is treated as filled when that asset's next candle
  arrives (orders fill at the next candle's open).

## Measured on the practice window (1–4 Dec 2026, 288 steps)

| version | practice score | final BTC | worst drawdown | trades | reversed window |
|---------|---------------|-----------|----------------|--------|-----------------|
| v1 literal recipe | 1.0582 | 1.0777 | 1.81% | 3 | 0.8026 |
| v2 breakout+dip | 1.0461 | 1.0769 | 2.86% | 7 | 0.9662 |
| v3 +96-step filter | 0.9851 | 0.9925 | 0.75% | 6 | 0.9714 |
| v4 +48-step + blow-off | 0.8690 | 0.9385 | 7.41% | 8 | 0.9205 |
| v5 breadth filter | 1.0472 | 1.0811 | 3.13% | 3 | 1.0000 |
| **v6 breadth + leader (this bot)** | **1.0362** | **1.0553** | **1.81%** | **1** | **1.0000** |

Reference points on the same window: buy-and-hold ETH 1.0689
(final 1.0886, drawdown 1.81%); hold-only 1.0000; kit momentum
baseline 0.6209.

## Why this version, and what it does not do

The practice rally is back-loaded (flat-to-down for steps 0–216, then a
rally to step 287), and its drawdown is dominated by two single-step
shocks (steps 272 and 277, −1.0% and −1.81%). Every take-profit rule
tested (extension above SMA-12, single-step blow-off, stall) either
fires too early in the rally — selling at step 248 and missing the rest
of the climb — or never fires at the top. So this bot takes no profit:
it enters on a confirmed market-wide trend, rides the leader, and exits
only on a trend break or a wide stop. That is the honest momentum play.

The reversed window (alt prices inverted, alts underperform BTC) scores
exactly 1.0000 with zero trades: the bot stays flat when there is no
uptrend, so it cannot lose in a falling regime.

Live leaderboard, 4 Dec 23:48 WIB (1,158 scored): the top-3 floor is
1.1106 and rising (rank 1: 1.2447, 50 trades — an active dip-harvesting
style; rank 10: 1.0904, "Breadth-Confirmed Leader Ride with Dip Leg",
4 trades). This bot's 1.0362 is below that floor. It is a clean, robust
momentum entry, not a prize-winning one in this window; the gap is
structural to the momentum approach here, and closing it would need a
different strategy (mean-reversion dip cycles in the chop phase), not
more tuning of these thresholds. Do not submit this version against a
1.1106 floor: rule 27 (beat the prize-zone floor AND the last scored
submission) fails on the floor alone.
