"""The four crypto roles from CLAUDE_CODE_PROMPT 2.md step 6, run once a day by .github/workflows/crypto-daily.yml.

Every role works under alpaca_crypto_kit/AGENT_RULES.md (hard rules). The kit's code makes every trading decision;
these roles only run its commands, check the output, explain it and report:

  Analyst       `signal --json`  -> plain-English explanation of each coin's score
  Risk officer  `plan --json`    -> GO / NO-GO with reasons (never edits anything)
  Trader        `trade`, once, only on GO and only when trading is switched on (CRYPTO_TRADING=on).
                Never --force, never --live.
  Reporter      `status` + the last line of state/journal.jsonl -> the daily note

Standard library only. Keys are read by the kit from the environment; this file never touches them.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "alpaca_crypto_kit"
OUT = ROOT / "crypto_ops" / "out"
RULES = (KIT / "AGENT_RULES.md").read_text(encoding="utf-8") if (KIT / "AGENT_RULES.md").exists() else ""
UNIVERSE = {"BTC", "ETH"}          # satellite coins are off in config/default.yaml
MAX_ORDER_USD = 50_000             # mirrors risk.max_order_usd; the risk officer only reads it


def cli(*args: str) -> tuple[int, str]:
    p = subprocess.run([sys.executable, "-m", "alpacacrypto.cli", *args], cwd=KIT, capture_output=True, text=True)
    return p.returncode, (p.stdout + ("\n" + p.stderr if p.stderr.strip() else "")).strip()


def _json_tail(text: str) -> dict:
    """The CLI may print a refresh line before the JSON; take the JSON object."""
    start = text.find("{")
    return json.loads(text[start:]) if start >= 0 else {}


# ------------------------------------------------------------------ Analyst
def analyst_note(sig: dict) -> list[str]:
    lines = [f"Signal for the daily bar of {sig.get('bar_date')} (UTC): target {sig.get('invested', 0):.0%} invested."]
    for c in sig.get("coins", []):
        sym, b, m = c["symbol"], c["breakout"], c["momentum"]
        rets = ", ".join(f"{k} {v:+.1%}" for k, v in (m.get("returns") or {}).items() if v is not None)
        up = sum(1 for v in (m.get("returns") or {}).values() if v is not None and v > 0)
        target = sig.get("targets", {}).get(sym, 0.0)
        lines.append(f"- {sym}: score {c['score']:.2f}. {b['models_long']} breakout models are long; "
                     f"momentum vote is {m['state']} ({up} of {len(m.get('returns') or {})} lookbacks up: {rets}). "
                     f"Target {target:.1%} of the bot's money.")
        for name, st in (b.get("models") or {}).items():
            if st.get("state") == "long":
                lines.append(f"  - {name} model is long; it switches off on a daily close below {st['stop']:.6g}.")
    return lines


# ------------------------------------------------------------------ Risk officer
def risk_review(plan: dict, kill_switch: bool) -> tuple[bool, list[str]]:
    """GO only if every check passes. Sells-only plans stay GO under a kill switch (that is the switch working)."""
    reasons, go = [], True
    orders = plan.get("orders", [])
    buys = [o for o in orders if o["side"] == "buy"]
    acct, risk = plan.get("account", {}), plan.get("risk", {})

    def no(msg):
        nonlocal go
        go = False
        reasons.append("NO-GO: " + msg)

    if plan.get("mode") != "paper":
        no(f"mode is {plan.get('mode')!r}, not paper")
    if acct.get("crypto_status") != "ACTIVE":
        no(f"crypto status is {acct.get('crypto_status')!r}")
    if kill_switch and buys:
        no("kill switch is active but the plan contains buys")
    stale = [n for n in risk.get("notes", []) + plan.get("notes", []) if "Stale data" in n]
    if stale and buys:
        no("stale data, yet the plan contains buys: " + "; ".join(stale))
    odd = sorted({o["symbol"] for o in orders} - UNIVERSE)
    if odd:
        no(f"orders for coins outside BTC/ETH: {odd}")
    bot_eq = float(acct.get("bot_equity") or 0)
    for o in orders:
        price = o.get("limit_price") or 0
        usd = o["notional"] if o.get("notional") is not None else (o.get("qty") or 0) * price
        if usd > MAX_ORDER_USD + 0.01:
            no(f"{o['side']} {o['symbol']} is ${usd:,.2f}, above the ${MAX_ORDER_USD:,} order cap")
        if o.get("client_order_id", "")[:4] != "ack-":
            no(f"{o['side']} {o['symbol']} has an unexpected order id {o.get('client_order_id')!r}")
    total_buys = sum(o["notional"] or 0 for o in buys)
    if bot_eq and total_buys > bot_eq * 1.0001:
        no(f"buys total ${total_buys:,.2f}, more than the bot's equity ${bot_eq:,.2f}")
    if risk.get("flatten"):
        reasons.append("note: risk rules say FLATTEN (sell everything)")
    if not risk.get("buys_allowed", True):
        reasons.append("note: buys are blocked by the risk rules today")
    for n in plan.get("notes", []):
        reasons.append("note: " + n)
    if go:
        reasons.insert(0, f"GO: {len(orders)} order(s) checked ({len(buys)} buy, {len(orders) - len(buys)} sell); "
                          f"paper mode, crypto ACTIVE, within caps")
    return go, reasons


# ------------------------------------------------------------------ Reporter
def reporter_note(status_text: str, journal: Path) -> list[str]:
    lines = ["Account (status):", *[f"    {ln}" for ln in status_text.splitlines() if ln.strip()]]
    if journal.exists() and journal.read_text().strip():
        last = json.loads(journal.read_text().strip().splitlines()[-1])
        lines.append(f"Last executed run: bar {last.get('bar_date')}, generated {last.get('generated_at')}")
        r = last.get("risk", {})
        lines.append(f"  drawdown {r.get('drawdown', 0):.1%}, change today {r.get('day_change', 0):+.1%}, "
                     f"buys {'allowed' if r.get('buys_allowed') else 'BLOCKED'}")
        for o in last.get("orders", []):
            res = o.get("result") or {}
            lines.append(f"  {o['side']} {o['symbol']}: {res.get('status')} filled {res.get('filled_qty')} "
                         f"@ {res.get('filled_avg_price')} {('(' + res['reason'] + ')') if res.get('reason') else ''}".rstrip())
        if not last.get("orders"):
            lines.append("  no orders that day")
    else:
        lines.append("No trades executed yet (journal is empty).")
    return lines


def main() -> int:
    now = datetime.now(timezone.utc)
    trading_on = os.environ.get("CRYPTO_TRADING", "off").strip().lower() == "on"
    kill = (KIT / "state" / "KILL_SWITCH").exists()
    note = [f"# Crypto desk, {now:%Y-%m-%d %H:%M} UTC", "",
            f"Paper only. Trading switch: {'ON' if trading_on else 'OFF (dry run: plan only, nothing sent)'}."
            + (" KILL SWITCH ACTIVE." if kill else ""), ""]
    rc_fail = 0

    rc, out = cli("signal", "--json")               # refreshes history first
    note += ["## Analyst", ""]
    if rc == 0:
        note += analyst_note(_json_tail(out))
    else:
        note.append(f"signal failed (exit {rc}):\n```\n{out[-1500:]}\n```")
        rc_fail = rc
    note.append("")

    rc, out = cli("plan", "--json", "--no-refresh")
    note += ["## Risk officer", ""]
    go = False
    if rc == 0:
        plan = _json_tail(out)
        go, reasons = risk_review(plan, kill)
        note += [f"- {r}" for r in reasons]
        note += [f"- {c['symbol']}: {c['why']}" for c in plan.get("coins", [])]
    else:
        note.append(f"plan failed (exit {rc}): NO-GO\n```\n{out[-1500:]}\n```")
        rc_fail = rc
    note.append("")

    note += ["## Trader", ""]
    if not trading_on:
        note.append("Not run: trading is switched off until the owner approves the first trade.")
    elif not go:
        note.append("Not run: the risk officer said NO-GO.")
    else:
        rc, out = cli("trade", "--no-refresh")       # never --force, never --live
        note.append(f"Ran `trade` once (exit {rc}):\n```\n{out[-2000:]}\n```")
        rc_fail = rc_fail or rc
    note.append("")

    rc, out = cli("status")
    note += ["## Reporter", "", *reporter_note(out if rc == 0 else f"status failed: {out[-500:]}",
                                                KIT / "state" / "journal.jsonl"), ""]
    note.append("Paper fills are more generous than real ones; a paper profit is not proof the strategy works.")

    OUT.mkdir(parents=True, exist_ok=True)
    text = "\n".join(note) + "\n"
    (OUT / f"{now:%Y-%m-%d}.md").write_text(text, encoding="utf-8")
    (OUT / "latest.md").write_text(text, encoding="utf-8")
    print(text)
    return rc_fail


if __name__ == "__main__":
    sys.exit(main())
