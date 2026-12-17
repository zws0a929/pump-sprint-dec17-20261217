"""Pump.fun 6H Paper Sprint (Dec 17) bot (agent-fun/replay/v2).

Where a dip-buyer waits for weakness, this bot rides strength that has
already been paid for. A mint qualifies when real money is visibly
arriving: at least 8 SOL of real quote reserve, at least 25 trades, the
reserve up at least 12% versus roughly 400 slots ago, and price holding
between 78% and 108% of its peak — near the highs, not chasing a
vertical candle and not catching a falling knife. It buys one 0.05 SOL
ticket per mint, ranked by reserve growth so the fastest inflow gets
the slot first when the five-position cap binds. Winners are given room
(take profit at +70%, then a 22% trailing give-back once up 30%),
losers are cut at -25%, and anything held 4,000 slots rotates out so
fresh inflow can take the slot. The 20-distinct-mint guardrail is
managed by a pace controller that relaxes the inflow bar in steps when
the bought count trails the clock, with a hard loosening past halfway
if 20 is not yet reached. A drawdown brake halves tickets beyond 20%
marked drawdown and stops buying beyond 32%, far from the 50%
guardrail. Fully deterministic — no clock, no randomness, no network;
the hello message and the batch stream of slot events are the only
inputs and the orders reply is a pure function of them.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL
TICKET = 50_000_000
MIN_TICKET = 12_000_000
MIN_RESERVE = 8 * SOL
MIN_TRADES = 25
MIN_GROWTH = 0.12
GROWTH_SPAN = 400
NEAR_PEAK_LOW = 0.78
NEAR_PEAK_HIGH = 1.08
TAKE_PROFIT = 1.70
STOP_LOSS = 0.75
TRAIL_ARM = 1.30
TRAIL_KEEP = 0.78
MAX_HOLD = 4_000
QUIET_LIMIT = 2_500
MINT_TARGET = 34  # pace target; the guardrail itself is 20 distinct mints
WINDOW_SLOTS = 54_000
SLIPPAGE_BPS = 1_800

start_slot = None
peak = {}
marks = {}          # mint -> sparse (slot, real reserve) samples
last_trade = {}
entered = set()
held_since = {}
best_ratio = {}
equity_peak = 0


def price_of(curve):
    if curve.virtual_token_reserves <= 0:
        return 0.0
    return curve.virtual_quote_reserves / curve.virtual_token_reserves


def mark_value(state, mint, held):
    curve = state.curves.get(mint)
    if curve is None:
        return held.cost_lamports
    return int(held.token_amount * price_of(curve))


def growth_of(mint, slot, reserve_now):
    past = None
    for mark_slot, mark_reserve in marks.get(mint, []):
        if mark_slot <= slot - GROWTH_SPAN:
            past = mark_reserve
        else:
            break
    if not past:
        return None
    return reserve_now / past - 1.0


def relief_level(state):
    if start_slot is None:
        return 0
    elapsed = max(state.slot - start_slot, 0)
    if elapsed > WINDOW_SLOTS // 2 and len(entered) < 20:
        return 3
    behind = MINT_TARGET * elapsed / WINDOW_SLOTS - len(entered)
    if behind >= 4:
        return 3
    if behind >= 2:
        return 2
    if behind >= 0.5:
        return 1
    return 0


def qualifies(state, mint, curve, relief):
    if mint in entered or mint in state.positions or curve.complete:
        return None
    if curve.real_quote_reserves < (MIN_RESERVE >> relief):
        return None
    if curve.trades < max(MIN_TRADES >> relief, 8):
        return None
    if state.slot - last_trade.get(mint, state.slot) > QUIET_LIMIT:
        return None
    price = price_of(curve)
    top = peak.get(mint, price)
    if price <= 0 or top <= 0:
        return None
    near = price / top
    if not (NEAR_PEAK_LOW - 0.09 * relief <= near <= NEAR_PEAK_HIGH + 0.10 * relief):
        return None
    growth = growth_of(mint, state.slot, curve.real_quote_reserves)
    if growth is None:
        # No lookback sample yet: only the loosest relief may proceed,
        # and only for a coin with real size already.
        return 0.0 if relief >= 3 and curve.real_quote_reserves >= 20 * SOL else None
    if growth < MIN_GROWTH - 0.05 * relief:
        return None
    return growth


def exits(state):
    orders = []
    for mint, held in list(state.positions.items()):
        if held.token_amount <= 0 or held.cost_lamports <= 0:
            continue
        held_since.setdefault(mint, state.slot)
        ratio = mark_value(state, mint, held) / held.cost_lamports
        best_ratio[mint] = max(best_ratio.get(mint, ratio), ratio)
        age = state.slot - held_since[mint]
        quiet = state.slot - last_trade.get(mint, state.slot)
        if (ratio >= TAKE_PROFIT or ratio <= STOP_LOSS
                or (best_ratio[mint] >= TRAIL_ARM and ratio <= best_ratio[mint] * TRAIL_KEEP)
                or age >= MAX_HOLD
                or (quiet >= QUIET_LIMIT and ratio < 1.05)):
            orders.append({"side": "sell", "mint": mint,
                           "token_amount": held.token_amount,
                           "max_slippage_bps": SLIPPAGE_BPS})
    return orders


def on_batch(state, batch):
    global start_slot, equity_peak
    if start_slot is None:
        start_slot = state.slot
    for event in batch["events"]:
        mint = event["mint"]
        curve = state.curves.get(mint)
        if curve is None:
            continue
        price = price_of(curve)
        if price > 0:
            peak[mint] = max(peak.get(mint, price), price)
        if event["event"] == "TradeEvent":
            last_trade[mint] = event["slot"]
            samples = marks.setdefault(mint, [])
            if not samples or event["slot"] - samples[-1][0] >= 100:
                samples.append((event["slot"], curve.real_quote_reserves))
                if len(samples) > 90:
                    del samples[:45]
    for mint in list(held_since):
        if mint not in state.positions:
            held_since.pop(mint, None)
            best_ratio.pop(mint, None)

    orders = exits(state)
    equity = state.cash + sum(mark_value(state, m, h)
                               for m, h in state.positions.items())
    equity_peak = max(equity_peak, equity)
    drawdown = 1.0 - equity / equity_peak if equity_peak > 0 else 0.0
    caps = state.hello["caps"]
    if drawdown >= 0.32:
        return orders[: caps["max_orders_per_batch"]]
    ticket = TICKET // 2 if drawdown >= 0.20 else TICKET

    relief = relief_level(state)
    ranked = []
    for mint, curve in state.curves.items():
        growth = qualifies(state, mint, curve, relief)
        if growth is not None:
            ranked.append((growth, curve.real_quote_reserves, mint))
    ranked.sort(reverse=True)

    room = caps["max_open_positions"] - state.committed_position_count()
    free = state.free_cash_lamports()
    tx = state.tx_fee_lamports()
    for _, _, mint in ranked:
        if room <= 0 or len(orders) >= caps["max_orders_per_batch"]:
            break
        amount = min(ticket, state.max_buy_lamports(mint))
        if amount < MIN_TICKET or free < amount + tx:
            continue
        orders.append({"side": "buy", "mint": mint,
                       "quote_lamports": amount,
                       "max_slippage_bps": SLIPPAGE_BPS})
        entered.add(mint)
        free -= amount + tx
        room -= 1
    return orders[: caps["max_orders_per_batch"]]


if __name__ == "__main__":
    makefun_bot.run(on_batch)
