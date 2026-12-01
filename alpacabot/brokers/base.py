"""Broker interface. Only paper implementations exist in this kit."""

from __future__ import annotations

from abc import ABC, abstractmethod


class LiveTradingRefused(RuntimeError):
    """Raised whenever anything tries to reach a live (real-money) endpoint."""


class Broker(ABC):
    is_paper: bool = True

    @abstractmethod
    def account(self) -> dict:
        """{'equity': float, 'cash': float, 'last_equity': float}"""

    @abstractmethod
    def positions(self) -> dict[str, float]:
        """{symbol: qty}"""

    @abstractmethod
    def submit(self, orders: list[dict]) -> list[dict]:
        """Submit orders; returns broker acknowledgements."""

    def fractionable(self, symbols: list[str]) -> dict[str, bool]:
        return {s: True for s in symbols}


class LiveBrokerStub(Broker):
    """Deliberately unusable. Going live is a human decision and a separate build."""

    is_paper = False

    def __init__(self, *a, **k):
        raise LiveTradingRefused("Live trading is not implemented in this kit. "
                                 "Graduation to real money is a human decision (curriculum M9).")

    def account(self) -> dict:  # pragma: no cover
        raise LiveTradingRefused()

    def positions(self) -> dict[str, float]:  # pragma: no cover
        raise LiveTradingRefused()

    def submit(self, orders: list[dict]) -> list[dict]:  # pragma: no cover
        raise LiveTradingRefused()
