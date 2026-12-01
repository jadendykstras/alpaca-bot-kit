"""alpacabot: an Alpaca-native trading pipeline for US stocks and ETFs, run by
one agent per step (data, trade manager, regime, signal, risk, execution, review).

Design rules baked into this package:
  * Paper trading only. Nothing here can place a live order; the Alpaca adapter
    refuses to start unless it is pointed at the paper endpoint.
  * Only instruments Alpaca can trade (US-listed stocks and ETFs). No futures.
  * Every indicator is causal (uses only data up to the bar being decided).
  * Every backtest charges slippage and regulatory fees.
  * Every step writes a machine-readable decision record an agent can review.
"""

__version__ = "0.1.0"
