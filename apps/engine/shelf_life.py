"""
Shelf life engine (ARCHITECTURE section 5). Pure Python, no Django imports.

Relative deterioration rate r(T) comes from FAO Agricultural Services Bulletin
152 Table 1 (https://www.fao.org/4/y5431e/y5431e04.htm). It describes a non
chilling sensitive commodity and is used here as an approximation.
"""

from collections.abc import Sequence
from dataclasses import dataclass

T_MIN = 0.0
T_MAX = 40.0

# (segment start C, Q10, r at segment start). Each segment spans 10 C.
SEGMENTS: tuple[tuple[float, float, float], ...] = (
    (0.0, 3.0, 1.0),
    (10.0, 2.5, 3.0),
    (20.0, 2.0, 7.5),
    (30.0, 1.5, 15.0),
)

SAFE = "safe"
TIGHT = "tight"
UNSAFE = "unsafe"


@dataclass(frozen=True)
class CropParams:
    """FAO reference storage values for one crop at one maturity."""

    ref_temp_low: float
    ref_temp_high: float
    life_days_low: float
    life_days_high: float
    min_safe_temp: float | None = None

    @property
    def ref_temp(self) -> float:
        """Midpoint of the reference temperature range."""
        return (self.ref_temp_low + self.ref_temp_high) / 2


@dataclass(frozen=True)
class RiskThresholds:
    """Risk band limits on the pessimistic fraction of life used (from settings)."""

    tight_from: float = 0.6
    unsafe_above: float = 0.9


@dataclass(frozen=True)
class Estimate:
    """
    Result for one lot at one moment.

    used_* are fractions of total life already used (1.0 means spoiled).
    Pessimistic uses the low reference life, optimistic the high one.
    remaining_hours_* count from now.
    """

    elapsed_hours: int
    used_pessimistic: float
    used_optimistic: float
    remaining_hours_pessimistic: float
    remaining_hours_optimistic: float
    band: str
    clamped: bool
    chilling: bool


def clamp_temperature(temp: float) -> tuple[float, bool]:
    """Clamp to the 0 to 40 C range of the rate table. Returns (value, was_clamped)."""
    clamped = min(max(temp, T_MIN), T_MAX)
    return clamped, clamped != temp


def relative_rate(temp: float) -> float:
    """r(T) inside its segment: r_start * Q10 ** ((T - T_start) / 10). T is clamped first."""
    temp, _ = clamp_temperature(temp)
    for start, q10, r_start in reversed(SEGMENTS):
        if temp >= start:
            return r_start * q10 ** ((temp - start) / 10)
    raise AssertionError("unreachable: temperature below the first segment")


def rate_temperature(crop: CropParams, effective_temp: float) -> tuple[float, bool, bool]:
    """
    Temperature used for the rate, plus (clamped, chilling) flags.

    Below the lowest safe temperature the cold does not extend life: the rate
    is taken at min_safe_temp and a chilling warning is raised.
    """
    temp, clamped = clamp_temperature(effective_temp)
    chilling = crop.min_safe_temp is not None and effective_temp < crop.min_safe_temp
    if chilling:
        temp = max(temp, crop.min_safe_temp)
    return temp, clamped, chilling


def life_days_at(crop: CropParams, temp: float) -> tuple[float, float]:
    """L(T) = L_ref * r(T_ref) / r(T) for the low and the high reference life, in days."""
    factor = relative_rate(crop.ref_temp) / relative_rate(temp)
    return crop.life_days_low * factor, crop.life_days_high * factor


def risk_band(used_pessimistic: float, thresholds: RiskThresholds) -> str:
    """Safe below tight_from, Tight from tight_from to unsafe_above, Unsafe above."""
    if used_pessimistic > thresholds.unsafe_above:
        return UNSAFE
    if used_pessimistic >= thresholds.tight_from:
        return TIGHT
    return SAFE


def extended_temperature(temps: Sequence[float], index: int) -> float:
    """Hourly air temperature at index. Past the end, repeat the last full day."""
    if index < len(temps):
        return temps[index]
    day = list(temps[-24:])
    return day[(index - len(temps)) % len(day)]


class _Walker:
    """Accumulates life used hour by hour and remembers warnings."""

    def __init__(self, crop: CropParams, temps: Sequence[float], offset: float) -> None:
        """Set up a walk over an hourly air temperature series with a storage offset."""
        if not temps:
            raise ValueError("temperature series is empty")
        self.crop = crop
        self.temps = temps
        self.offset = offset
        self.clamped = False
        self.chilling = False

    def hour_fractions(self, index: int) -> tuple[float, float]:
        """Fraction of life used in hour `index`, pessimistic and optimistic."""
        effective = extended_temperature(self.temps, index) + self.offset
        temp, clamped, chilling = rate_temperature(self.crop, effective)
        self.clamped |= clamped
        self.chilling |= chilling
        low_days, high_days = life_days_at(self.crop, temp)
        return 1 / (low_days * 24), 1 / (high_days * 24)

    def used_between(self, start: int, hours: int) -> tuple[float, float]:
        """Life used over `hours` hours from index `start`."""
        pess = opt = 0.0
        for index in range(start, start + hours):
            p, o = self.hour_fractions(index)
            pess += p
            opt += o
        return pess, opt

    def hours_until_spoiled(self, start: int, used: float, pessimistic: bool) -> float:
        """Walk from `start` until the sum reaches 1. The last hour is interpolated."""
        if used >= 1:
            return 0.0
        hours = 0
        while True:
            p, o = self.hour_fractions(start + hours)
            step = p if pessimistic else o
            if used + step >= 1:
                return hours + (1 - used) / step
            used += step
            hours += 1


def estimate(
    crop: CropParams,
    temps: Sequence[float],
    elapsed_hours: int,
    offset: float,
    thresholds: RiskThresholds,
) -> Estimate:
    """
    Estimate life used and remaining for one lot.

    temps: hourly air temperatures, index 0 is the harvest hour and index
    elapsed_hours is now. offset: storage condition offset in C.
    """
    walker = _Walker(crop, temps, offset)
    used_p, used_o = walker.used_between(0, elapsed_hours)
    remaining_p = walker.hours_until_spoiled(elapsed_hours, used_p, pessimistic=True)
    remaining_o = walker.hours_until_spoiled(elapsed_hours, used_o, pessimistic=False)
    return Estimate(
        elapsed_hours=elapsed_hours,
        used_pessimistic=used_p,
        used_optimistic=used_o,
        remaining_hours_pessimistic=remaining_p,
        remaining_hours_optimistic=remaining_o,
        band=risk_band(used_p, thresholds),
        clamped=walker.clamped,
        chilling=walker.chilling,
    )


def life_used_during(
    crop: CropParams, temps: Sequence[float], start: int, hours: int, offset: float
) -> tuple[float, float]:
    """Life used (pessimistic, optimistic) over `hours` hours from index `start` under one offset."""
    return _Walker(crop, temps, offset).used_between(start, hours)


def remaining_from(
    crop: CropParams, temps: Sequence[float], start: int, used: tuple[float, float], offset: float
) -> tuple[float, float]:
    """Hours left (pessimistic, optimistic) from index `start`, given life already used, under one offset."""
    walker = _Walker(crop, temps, offset)
    return (
        walker.hours_until_spoiled(start, used[0], pessimistic=True),
        walker.hours_until_spoiled(start, used[1], pessimistic=False),
    )
