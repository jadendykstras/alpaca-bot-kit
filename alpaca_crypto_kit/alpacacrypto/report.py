"""Charts and the markdown backtest report."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import Config
from .metrics import fmt_num, fmt_pct

# Validated categorical slots (light surface): blue, orange, aqua. Colour follows the
# entity in every chart: strategy = blue, morning core = orange, BTC = aqua.
SERIES = {
    "Strategy (default)": "#257de0",
    "This morning's trend core (BTC+ETH)": "#f47230",
    "Buy & hold BTC": "#00b894",
}
SHORT = {
    "Strategy (default)": "Strategy",
    "This morning's trend core (BTC+ETH)": "Morning trend core",
    "Buy & hold BTC": "Buy & hold BTC",
}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"


def _style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#bbbbbb")
    ax.tick_params(colors=TEXT2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def make_charts(bench: dict, out: Path) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    files = []
    # 1) growth of $1, log scale
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=150)
    ends = []
    for name, color in SERIES.items():
        eq = bench[name].equity
        ax.plot(eq.index, eq.values, color=color, linewidth=2, label=SHORT[name])
        ends.append([np.log10(eq.iloc[-1]), f"{SHORT[name]}  ${eq.iloc[-1]:,.0f}"])
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}" if v >= 1 else f"${v:.2f}"))
    ax.set_title("Growth of $1, Jul 2016 to Dec 2026 (log scale, after Alpaca fees)", loc="left", fontsize=11, color=TEXT)
    _style(ax)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left", labelcolor=TEXT)
    # Direct labels in the right margin, nudged apart so they never overlap.
    lo, hi = np.log10(ax.get_ylim())
    gap = (hi - lo) * 0.06
    ends.sort(key=lambda e: e[0])
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + gap)
    for y, text in ends:
        ax.annotate(text, xy=(1.0, 10 ** y), xycoords=("axes fraction", "data"), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=8.5, color=TEXT, annotation_clip=False)
    fig.tight_layout()
    fig.subplots_adjust(right=0.82)
    f = out / "growth_of_1.png"
    fig.savefig(f)
    plt.close(fig)
    files.append(f.name)

    # 2) drawdowns
    fig, ax = plt.subplots(figsize=(9, 3.6), dpi=150)
    for name in ("Buy & hold BTC", "Strategy (default)"):
        eq = bench[name].equity
        dd = eq / eq.cummax() - 1
        ax.plot(dd.index, dd.values * 100, color=SERIES[name], linewidth=1.6, label=SHORT[name])
        lo = dd.idxmin()
        ax.annotate(f"{SHORT[name]} worst {dd.min() * 100:.0f}%", xy=(lo, dd.min() * 100), xytext=(8, -4),
                    textcoords="offset points", fontsize=8.5, color=TEXT)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_title("Drop from previous peak", loc="left", fontsize=11, color=TEXT)
    ax.set_ylim(top=3)
    _style(ax)
    ax.legend(frameon=False, fontsize=8.5, loc="lower left", labelcolor=TEXT)
    fig.tight_layout()
    f = out / "drawdowns.png"
    fig.savefig(f)
    plt.close(fig)
    files.append(f.name)

    # 3) exposure
    fig, ax = plt.subplots(figsize=(9, 2.8), dpi=150)
    w = bench["Strategy (default)"].weights.sum(axis=1) * 100
    ax.fill_between(w.index, 0, w.values, color=SERIES["Strategy (default)"], alpha=0.25, linewidth=0)
    ax.plot(w.index, w.values, color=SERIES["Strategy (default)"], linewidth=1.2)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_ylim(0, 100)
    ax.set_title("Strategy: share of the account in crypto (rest is cash)", loc="left", fontsize=11, color=TEXT)
    _style(ax)
    fig.tight_layout()
    f = out / "exposure.png"
    fig.savefig(f)
    plt.close(fig)
    files.append(f.name)
    return files


def _table(rows: list[dict], cols: list[tuple[str, str, str]]) -> str:
    head = "| " + " | ".join(c[1] for c in cols) + " |"
    sep = "|" + "|".join("---" if i == 0 else "---:" for i in range(len(cols))) + "|"
    lines = [head, sep]
    for r in rows:
        cells = []
        for key, _, kind in cols:
            v = r.get(key)
            if kind == "pct":
                cells.append(fmt_pct(v))
            elif kind == "num":
                cells.append(fmt_num(v))
            elif kind == "x":
                cells.append("n/a" if v is None else f"{v:.1f}x")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def write_report(res: dict, cfg: Config, path: Path, charts: list[str], data_path: str) -> None:
    st = res["study"]
    p = st.panel
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    main = next(r for r in res["rows"] if r["name"] == "Strategy (default)")
    L = []
    L.append("# Backtest report: two-engine crypto trend strategy for Alpaca\n")
    L.append(f"Generated {now} from `{data_path}`: Coinbase daily candles, {p.dates[0].date()} to "
             f"{p.dates[-1].date()}, {len(p.symbols)} coins that Alpaca lists. Test window starts "
             f"{st.start} (the first day BTC has a full year of history).\n")
    L.append("Costs in every test: Alpaca's tier-1 taker fee (0.25%) plus 0.05% slippage on every trade, "
             "unless a row says otherwise. Trades fill at the next day's open, after the signal is known. "
             "Returns are before taxes. Cash earns nothing in these tests.\n")
    L.append("## Headline\n")
    L.append(_table(res["rows"], [
        ("name", "", "s"), ("cagr", "Yearly return", "pct"), ("vol", "Volatility", "pct"),
        ("sharpe", "Sharpe", "num"), ("max_drawdown", "Worst drop", "pct"), ("calmar", "Return / worst drop", "num"),
        ("avg_exposure", "Avg invested", "pct"), ("cost_per_year", "Costs / yr", "pct"),
        ("post_pub", "Apr 2025 - now", "pct"),
    ]))
    L.append("\n'Apr 2025 - now' is the stretch after the breakout paper's data ends, so neither engine's "
             "rules could have been fitted to it. 'This morning's trend core' is crypto_bot_kit's trend core "
             "re-implemented from its default settings; its funding-rate filter (which only ever shrinks "
             "positions) is left out because it needs perpetual-futures data.\n")
    for c in charts:
        L.append(f"![{c}]({c})\n")
    L.append("## Year by year\n")
    yrs = res["years"].copy()
    yrs.columns = [SHORT.get(c, c) for c in yrs.columns]
    head = "| Year | " + " | ".join(yrs.columns) + " |"
    L.append(head)
    L.append("|---|" + "---:|" * len(yrs.columns))
    for y, row in yrs.iterrows():
        label = f"{y} (from Jul 20)" if y == yrs.index[0] else (f"{y} (to {p.dates[-1].strftime('%b %d')})" if y == yrs.index[-1] else str(y))
        L.append(f"| {label} | " + " | ".join(fmt_pct(v) for v in row.values) + " |")
    L.append("")
    L.append("## Sub-periods (yearly return within each period)\n")
    L.append(_table(res["rows"], [("name", "", "s"), ("p_2016", "Jul 2016-2018", "pct"), ("p_2019", "2019-2021", "pct"),
                                  ("p_2022", "2022-2024", "pct"), ("p_2025", "2025-now", "pct")]))
    L.append("")
    L.append("## Robustness: change one thing at a time\n")
    L.append("Every row below changes a single setting from the default. A strategy that only works at one "
             "exact setting is usually a fluke; this one should look similar across nearby settings.\n")
    grid = [dict(g, name=f"{g['group']}: {g['name']}") for g in res["grid"]]
    L.append(_table(grid, [("name", "", "s"), ("cagr", "Yearly return", "pct"), ("sharpe", "Sharpe", "num"),
                           ("max_drawdown", "Worst drop", "pct"), ("turnover_per_year", "Turnover / yr", "x"),
                           ("cost_per_year", "Costs / yr", "pct"), ("post_pub", "Apr 2025 - now", "pct")]))
    rt = res["random"]
    L.append("\n## Does the timing matter? (random-timing test)\n")
    L.append(f"{rt['n']} copies of the strategy were run with each coin's signal shifted to random dates. They "
             f"hold the same coins, for the same share of the time, at the same sizes; only the timing is "
             f"scrambled.\n")
    L.append(f"- Real strategy Sharpe: **{rt['real_sharpe']:.2f}**")
    L.append(f"- Scrambled copies: median {rt['median_sharpe']:.2f}, 95th percentile {rt['p95_sharpe']:.2f}, best {rt['max_sharpe']:.2f}")
    L.append(f"- Share of scrambled copies at least as good as the real one: **{rt['p_value']:.3f}**\n")
    L.append("## What it holds right now\n")
    lw = res["last_weights"]
    if lw:
        L.append("As of the last close in the data: " + ", ".join(f"{k} {v * 100:.1f}%" for k, v in lw.items()) + ".\n")
    else:
        L.append(f"As of the last close in the data ({p.dates[-1].date()}): **0% invested (all cash)**.\n")
    for s in res["snapshot"]:
        b, m = s["breakout"], s["momentum"]
        rets = ", ".join(f"{k} {v * 100:+.0f}%" for k, v in m["returns"].items() if v is not None)
        L.append(f"- **{s['symbol']}** at ${s['close']:,.2f}: score {s['score']:.2f}. Breakout models long: "
                 f"{b['models_long']}. Momentum vote: {m['state']} ({rets}).")
    L.append("")
    L.append("## Read this before trusting the numbers\n")
    L.append("- **Past results, one history.** 2016-2021 contained the biggest crypto bull runs on record. "
             "Most of the long-run return comes from them; 2022 to now was much flatter.")
    L.append("- **Coin choice.** BTC and ETH were picked because they are the deepest markets on Alpaca, "
             "but we also know today that they survived and led. That flatters any BTC/ETH test.")
    L.append("- **Two strategies were compared, and this one was built from both.** The breakout engine comes "
             "from a published paper and the momentum engine was written before any of this data was "
             "tested, but the satellite on/off choice and the 50% risk setting were made after seeing "
             "results. Expect live results to be worse than the backtest.")
    L.append("- **Coinbase prices, Alpaca fills.** Alpaca now prices crypto on its own exchange, so fills can "
             "differ from Coinbase by a few hundredths of a percent; the 0.05% slippage allowance covers "
             "normal days, not crashes.")
    L.append("- **Paper fills are too kind.** Alpaca paper trading does not charge real slippage. Judge the "
             "bot by its signals and risk behaviour in paper, not its paper P&L.")
    L.append("- **Not financial advice.** This is a research tool. Moving to real money is your decision.\n")
    L.append("## Settings used\n")
    s, z, u, r = cfg.signal, cfg.sizing, cfg.universe, cfg.rebalance
    L.append(f"- Breakout lookbacks: {s.lookbacks}; momentum lookbacks: {s.momentum_lookbacks} "
             f"(enter at {s.momentum_entry:+.1f}, exit at {s.momentum_exit:+.1f}); breakout share {s.breakout_share:.2f}")
    L.append(f"- Coins: core {u.core} with {u.core_risk_share:.0%} of risk; satellite top {u.top_k} "
             f"(BTC gate {'on' if u.btc_gate else 'off'})")
    L.append(f"- Sizing: target_vol {z.target_vol:.2f} per position, vol window {z.vol_window}d, cap "
             f"{z.max_position_multiplier:.1f}x, max {z.max_weight:.0%} per coin, max {z.max_gross:.0%} total")
    L.append(f"- Trading band: {r.band_abs:.1%} of equity or {r.band_rel:.0%} of target; fills at {r.fill}")
    L.append(f"- Costs: fee {cfg.costs.fee_rate:.2%} + slippage {cfg.costs.slippage_rate:.2%} per trade\n")
    L.append("Reproduce: `python -m alpacacrypto.cli research`\n")
    path.write_text("\n".join(L))
