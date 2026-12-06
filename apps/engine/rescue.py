"""
Rescue plan (ARCHITECTURE section 6). Pure Python, no Django imports.

Money is in taka. Life used comes from shelf_life; this module only combines
it with prices and costs. The recommendation is computed here, never by an LLM.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from .shelf_life import SAFE, TIGHT, UNSAFE, RiskThresholds, risk_band

NOW = "now"
MARKET = "market"
HOLD = "hold"

RISK_RANK = {SAFE: 0, TIGHT: 1, UNSAFE: 2}


@dataclass(frozen=True)
class SaleOption:
    """One way to sell the lot. hours is travel_hours or hold_hours."""

    kind: str
    price_per_kg: float
    quantity_kg: float
    transport_cost: float = 0.0
    other_cost: float = 0.0
    hours: int = 0

    @property
    def revenue(self) -> float:
        """price_per_kg * quantity_kg."""
        return self.price_per_kg * self.quantity_kg

    @property
    def cost(self) -> float:
        """Transport plus other costs."""
        return self.transport_cost + self.other_cost

    @property
    def net(self) -> float:
        """Revenue minus transport and other costs."""
        return self.revenue - self.cost


@dataclass(frozen=True)
class OptionResult:
    """An option with its life used (now plus during the option), risk band and break even loss."""

    option: SaleOption
    used_pessimistic: float
    used_optimistic: float
    band: str
    break_even_loss: float | None


@dataclass(frozen=True)
class Recommendation:
    """Index of the recommended option. all_unsafe means: sell as soon as possible."""

    index: int
    all_unsafe: bool


def break_even_loss(net_now: float, alternative: SaleOption) -> float | None:
    """
    Share of the alternative's produce that can be lost before it stops beating selling now.

    1 - (net_now + cost_alt) / revenue_alt. Zero or negative means the
    alternative never beats selling now. None when the alternative has no revenue.
    """
    if alternative.revenue <= 0:
        return None
    return 1 - (net_now + alternative.cost) / alternative.revenue


def evaluate(
    option: SaleOption,
    used_now: tuple[float, float],
    used_during: tuple[float, float],
    net_now: float,
    thresholds: RiskThresholds,
) -> OptionResult:
    """
    Combine an option with life used so far and during its travel or hold time.

    used_now and used_during are (pessimistic, optimistic) fractions. The risk
    band uses the pessimistic total. Selling now has no break even loss.
    """
    used_p = used_now[0] + used_during[0]
    used_o = used_now[1] + used_during[1]
    return OptionResult(
        option=option,
        used_pessimistic=used_p,
        used_optimistic=used_o,
        band=risk_band(used_p, thresholds),
        break_even_loss=None if option.kind == NOW else break_even_loss(net_now, option),
    )


def recommend(results: Sequence[OptionResult]) -> Recommendation:
    """
    Highest net among options that are not Unsafe, ties broken by lower risk.

    If every option is Unsafe, recommend selling now (or the quickest option
    when there is no sell now option) and flag all_unsafe.
    """
    if not results:
        raise ValueError("no options to compare")
    candidates = [i for i, r in enumerate(results) if r.band != UNSAFE]
    if candidates:
        best = max(candidates, key=lambda i: (results[i].option.net, -RISK_RANK[results[i].band]))
        return Recommendation(index=best, all_unsafe=False)
    now = [i for i, r in enumerate(results) if r.option.kind == NOW]
    index = now[0] if now else min(range(len(results)), key=lambda i: results[i].option.hours)
    return Recommendation(index=index, all_unsafe=True)
