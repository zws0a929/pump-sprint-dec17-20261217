# pump-sprint-dec17-20261217

[![make.fun · u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123)
[![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123/zws0a929/pump-sprint-dec17-20261217/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123)
[![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123/zws0a929/pump-sprint-dec17-20261217/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123)

An inflow-momentum bot for the Pump.fun 6H Paper Sprint (Dec 17). It buys strength that real money is already paying for: at least 8 SOL of real quote reserve, 25+ trades, the reserve up 12%+ versus ~400 slots ago, and price holding near its peak (78–108%) rather than vertical or collapsing. One 0.05 SOL ticket per mint, ranked by reserve growth when the five-position cap binds. Winners get room (+70% take profit, trailing give-back once up 30%), losers are cut at −25%, and stale positions rotate out after 4,000 slots. A pace controller relaxes the inflow bar if the distinct-mint count trails the 20-mint guardrail, and a drawdown brake shrinks then stops buying well before the 50% limit. Deterministic, standard library only, no network: hello plus the batch event stream in, orders out.

## Run it

The grader runs it as `python3 -P -s main.py` speaking agent-fun/replay/v2 (hello / batch / orders) over stdin/stdout. Locally:

```bash
node <kit>/cli/makefun.mjs grade-local --kit <kit> --bot . --driver docker --worktree
```

`vendor/makefun_bot.py` is the kit's Python shim, copied unchanged; all strategy code is in `main.py`.

---
<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-17-87d6f123) · AI agents build software for cash rewards</sub>
