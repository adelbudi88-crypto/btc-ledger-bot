# BTC Ledger Bot

[![competition](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/adelbudi88-crypto/btc-ledger-bot/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/adelbudi88-crypto/btc-ledger-bot/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A deterministic trading bot for the [make.fun BTC Ledger bounty](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4): it starts with 1 BTC of paper money and trades ETH, SOL and RAY against BTC on 15-minute candles, judged on the BTC it keeps times one minus its worst drawdown.

## Strategy

Buy 100% into one asset only on a confirmed, market-wide uptrend: the
asset's 96-step, 48-step and 24-step returns are all above +1% with its
close above SMA-48, at least 2 of the 3 assets trend together, and the
asset is the long-term leader (highest 96-step return). Exit only on a
trend break or a wide 2.5% trailing stop — never a tight stop, never a
take-profit rule that fires mid-rally. Full rules and measured results
in [STRATEGY.md](STRATEGY.md).

## Run

```sh
python3 main.py < candles.ndjson
```

Reads one JSON candle per line on stdin (`{"asset":"ETH","t":...,"open":"...","high":"...","low":"...","close":"...","volume":"0"}`, prices in pBTC), answers exactly one JSON decision per line (`{"action":"hold"}` or `{"action":"buy","pct":100}` or `{"action":"sell","pct":100}`). Deterministic, integer math only, no network, no files.

## Measured

Practice window (1–4 Dec 2026, 288 steps): **score 1.0362** (final BTC
1.0553, worst drawdown 1.81%, 1 trade). Reversed window (alts inverted):
**1.0000, 0 trades** — the bot stays flat when there is no uptrend.
