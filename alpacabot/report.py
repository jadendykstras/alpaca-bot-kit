"""Markdown reports for backtests."""

from __future__ import annotations

from tabulate import tabulate

from .backtest import BacktestResult

COLS = [("cagr", "CAGR", "{:.1%}"), ("vol", "Vol", "{:.1%}"), ("sharpe", "Sharpe", "{:.2f}"),
        ("max_dd", "Max DD", "{:.1%}"), ("calmar", "Calmar", "{:.2f}")]


def _row(name: str, s: dict) -> list:
    return [name] + [fmt.format(s.get(k, 0.0)) for k, _, fmt in COLS]


def backtest_report(res: BacktestResult, title: str, note: str = "") -> str:
    lines = [f"# {title}", ""]
    if note:
        lines += [note, ""]
    lines += [f"Period: {res.equity.index[0].date()} to {res.equity.index[-1].date()} "
              f"(out-of-sample from {res.oos_start.date()})", ""]
    for which, label in (("all", "Full period"), ("oos", "Out-of-sample only")):
        b = res.bench_stats(which)
        rows = [_row("Strategy", res.stats(which)), _row("SPY buy & hold", b["spy_buy_hold"]),
                _row("Equal-weight universe buy & hold", b["equal_weight_buy_hold"])]
        lines += [f"## {label}", "", tabulate(rows, headers=[""] + [h for _, h, _ in COLS], tablefmt="github"), ""]
    s = res.stats("all")
    lines += ["## Trading", "",
              f"- Average exposure: {s['avg_exposure']:.0%} of equity",
              f"- Annual turnover: {s['annual_turnover']:.1f}x equity",
              f"- Fees paid (regulatory model): ${res.fees:,.2f}",
              f"- Fills: {len(res.fills)}"]
    if res.rsi2_trades:
        rets = [t["ret"] for t in res.rsi2_trades]
        lines.append(f"- RSI(2) trades: {len(rets)}, mean {sum(rets) / len(rets):+.2%}, "
                     f"hit rate {sum(r > 0 for r in rets) / len(rets):.0%}")
    for n in res.notes:
        lines.append(f"- NOTE: {n}")
    lines += ["", "Backtests are simulations with assumed costs, not forecasts. Not financial advice."]
    return "\n".join(lines)
