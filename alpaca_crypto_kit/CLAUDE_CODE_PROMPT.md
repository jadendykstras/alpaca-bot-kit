# Paste everything below into Claude Code, from inside your trading agents repo

I've unzipped a kit called `alpaca_crypto_kit/` next to this repo (or inside it). It is a
daily, long-only BTC/ETH trend strategy for Alpaca crypto, with a backtester, real price
data, an Alpaca paper-trading executor and 41 tests. Read `alpaca_crypto_kit/README.md`
and `alpaca_crypto_kit/AGENT_RULES.md` first.

## Goal

Connect this strategy to my agents so they paper-trade BTC and ETH on Alpaca once a day,
with the strategy code making every trading decision and the agents checking, explaining
and reporting.

## Steps

1. **Look before you change anything.** Read this repo's structure: how agents are defined,
   how they are scheduled, how config and secrets are handled, and how the existing Alpaca
   stock agents talk to Alpaca. Follow the same conventions. Do not modify shared code
   (risk handling, order routing, other agents' prompts) without asking me first.
2. **Install and test.** Use this repo's Python environment. Install
   `alpaca_crypto_kit/requirements.txt`, then run `python -m pytest -q` inside the kit.
   Expect 41 passing. If anything fails, stop and show me.
3. **Refresh data and reproduce the report.** Run `python -m alpacacrypto.cli fetch-data`,
   then `python -m alpacacrypto.cli research`. Compare the new
   `reports/BACKTEST_REPORT.md` headline with the shipped one: numbers before 1 Dec 2026
   should match closely; tell me about any big difference.
4. **Alpaca keys.** I will create a separate Alpaca paper account for crypto and give you
   its keys through environment variables `ALPACA_API_KEY_ID` / `ALPACA_API_SECRET_KEY`
   (or a git-ignored `.env`). Never print, log or commit keys. If I'd rather share the stock
   account, set `live.capital_fraction` to the share I give you, and tell me the trade-off
   described in the README.
5. **Dry run.** Run `python -m alpacacrypto.cli status` and `plan --json` against the paper
   account. Show me the output. Do not run `trade` until I say so.
6. **Agents.** Create (or extend existing agents into) four roles, each loading
   `AGENT_RULES.md` as hard rules:
   - Analyst: runs `signal --json` and explains each coin's score in plain English.
   - Risk officer: runs `plan --json`, checks the risk notes, blocked buys and order sizes,
     and gives a go / no-go.
   - Trader: on "go", runs `trade` once. Never `--force`, never `--live`.
   - Reporter: after the run, summarizes `state/journal.jsonl` and `status` for me:
     holdings, orders and fills, equity, drawdown, anything blocked or unusual.
7. **Schedule.** Run the cycle daily at 00:05 UTC using this repo's scheduler (or
   `scripts/run_daily.sh` with cron). Log to `state/`.
8. **Acceptance checks.** Show me: tests passing, the refreshed report headline, one
   `plan` output, and the schedule entry. Then wait for my OK before the first `trade`.

## Hard limits for you while doing this

- Paper only. Never set `live.mode: live`, `ALLOW_LIVE_TRADING`, or `--live`.
- Do not change the strategy or risk defaults in `config/default.yaml`. If you think a
  setting should change, explain why and let me decide.
- Never delete `state/KILL_SWITCH` if it exists.
- `crypto_bot_kit` (from this morning) shares this kit's momentum engine. Keep its
  curriculum if the agents use it, but do not run both kits' trading on the same account.
- At the end, give me a short summary of what you changed and anything you had to guess.
