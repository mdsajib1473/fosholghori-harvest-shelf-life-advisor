"""Engine tests: ARCHITECTURE section 5 check values, rate table, clamping, chilling, offsets, rescue plan."""

from unittest import TestCase

from apps.engine.rescue import HOLD, MARKET, NOW, OptionResult, SaleOption, break_even_loss, evaluate, recommend
from apps.engine.shelf_life import (
    SAFE,
    TIGHT,
    UNSAFE,
    CropParams,
    RiskThresholds,
    estimate,
    extended_temperature,
    life_days_at,
    life_used_during,
    relative_rate,
    risk_band,
)

RED_TOMATO = CropParams(ref_temp_low=8, ref_temp_high=10, life_days_low=8, life_days_high=10, min_safe_temp=10)
CAULIFLOWER = CropParams(ref_temp_low=0, ref_temp_high=0, life_days_low=21, life_days_high=28, min_safe_temp=None)
THRESHOLDS = RiskThresholds(tight_from=0.6, unsafe_above=0.9)


class CheckValueTests(TestCase):
    def test_red_tomato_at_25(self):
        low, high = life_days_at(RED_TOMATO, 25)
        self.assertAlmostEqual(low, 2.03, places=2)
        self.assertAlmostEqual(high, 2.53, places=2)

    def test_cauliflower_at_20(self):
        low, high = life_days_at(CAULIFLOWER, 20)
        self.assertAlmostEqual(low, 2.80, places=2)
        self.assertAlmostEqual(high, 3.73, places=2)

    def test_timeline_walk_matches_constant_life(self):
        est = estimate(RED_TOMATO, [25.0] * 24, 0, 0.0, THRESHOLDS)
        low, high = life_days_at(RED_TOMATO, 25)
        self.assertAlmostEqual(est.remaining_hours_pessimistic, low * 24, places=6)
        self.assertAlmostEqual(est.remaining_hours_optimistic, high * 24, places=6)

    def test_elapsed_hours_reduce_remaining(self):
        est = estimate(RED_TOMATO, [25.0] * 24, 12, 0.0, THRESHOLDS)
        low, _ = life_days_at(RED_TOMATO, 25)
        self.assertAlmostEqual(est.remaining_hours_pessimistic, low * 24 - 12, places=6)
        self.assertAlmostEqual(est.used_pessimistic, 12 / (low * 24), places=9)


class RateTableTests(TestCase):
    def test_segment_starts(self):
        for temp, expected in ((0, 1.0), (10, 3.0), (20, 7.5), (30, 15.0), (40, 22.5)):
            self.assertAlmostEqual(relative_rate(temp), expected, places=9)

    def test_segments_are_continuous(self):
        for boundary in (10, 20, 30):
            self.assertAlmostEqual(relative_rate(boundary - 1e-9), relative_rate(boundary), places=6)

    def test_rate_increases_with_temperature(self):
        rates = [relative_rate(t / 2) for t in range(0, 81)]
        self.assertEqual(rates, sorted(rates))


class ClampingTests(TestCase):
    def test_rate_clamped_to_range(self):
        self.assertEqual(relative_rate(-5), relative_rate(0))
        self.assertEqual(relative_rate(45), relative_rate(40))

    def test_estimate_flags_clamping(self):
        self.assertTrue(estimate(CAULIFLOWER, [45.0] * 24, 0, 0.0, THRESHOLDS).clamped)
        self.assertTrue(estimate(CAULIFLOWER, [-3.0] * 24, 0, 0.0, THRESHOLDS).clamped)
        self.assertFalse(estimate(CAULIFLOWER, [25.0] * 24, 0, 0.0, THRESHOLDS).clamped)

    def test_offset_pushes_past_limit(self):
        self.assertTrue(estimate(CAULIFLOWER, [35.0] * 24, 0, 8.0, THRESHOLDS).clamped)


class ChillingTests(TestCase):
    def test_cold_does_not_extend_life(self):
        cold = estimate(RED_TOMATO, [5.0] * 24, 0, 0.0, THRESHOLDS)
        at_limit = estimate(RED_TOMATO, [10.0] * 24, 0, 0.0, THRESHOLDS)
        self.assertTrue(cold.chilling)
        self.assertFalse(at_limit.chilling)
        self.assertAlmostEqual(cold.remaining_hours_pessimistic, at_limit.remaining_hours_pessimistic)

    def test_no_warning_without_min_safe_temp(self):
        self.assertFalse(estimate(CAULIFLOWER, [2.0] * 24, 0, 0.0, THRESHOLDS).chilling)


class OffsetTests(TestCase):
    def test_offset_equals_warmer_air(self):
        with_offset = estimate(RED_TOMATO, [25.0] * 24, 3, 8.0, THRESHOLDS)
        warmer = estimate(RED_TOMATO, [33.0] * 24, 3, 0.0, THRESHOLDS)
        self.assertAlmostEqual(with_offset.remaining_hours_pessimistic, warmer.remaining_hours_pessimistic)
        self.assertLess(with_offset.remaining_hours_pessimistic, estimate(RED_TOMATO, [25.0] * 24, 3, 0.0, THRESHOLDS).remaining_hours_pessimistic)

    def test_life_used_during_option(self):
        p, o = life_used_during(RED_TOMATO, [25.0] * 24, 0, 6, 0.0)
        low, high = life_days_at(RED_TOMATO, 25)
        self.assertAlmostEqual(p, 6 / (low * 24))
        self.assertAlmostEqual(o, 6 / (high * 24))


class TimelineTests(TestCase):
    def test_repeats_last_full_day(self):
        temps = [float(h) for h in range(48)]
        self.assertEqual(extended_temperature(temps, 47), 47.0)
        self.assertEqual(extended_temperature(temps, 48), 24.0)
        self.assertEqual(extended_temperature(temps, 48 + 25), 25.0)

    def test_short_series_cycles(self):
        self.assertEqual(extended_temperature([1.0, 2.0], 5), 2.0)

    def test_already_spoiled(self):
        est = estimate(RED_TOMATO, [35.0] * 72, 72, 0.0, THRESHOLDS)
        self.assertEqual(est.remaining_hours_pessimistic, 0.0)
        self.assertEqual(est.band, UNSAFE)


class RiskBandTests(TestCase):
    def test_boundaries(self):
        self.assertEqual(risk_band(0.0, THRESHOLDS), SAFE)
        self.assertEqual(risk_band(0.5999, THRESHOLDS), SAFE)
        self.assertEqual(risk_band(0.6, THRESHOLDS), TIGHT)
        self.assertEqual(risk_band(0.9, THRESHOLDS), TIGHT)
        self.assertEqual(risk_band(0.9001, THRESHOLDS), UNSAFE)


class BreakEvenTests(TestCase):
    def test_positive(self):
        # net_now 3000, alternative revenue 5200, cost 600: 1 - 3600 / 5200
        alt = SaleOption(kind=MARKET, price_per_kg=26, quantity_kg=200, transport_cost=500, other_cost=100)
        self.assertAlmostEqual(break_even_loss(3000, alt), 1 - 3600 / 5200)

    def test_zero(self):
        alt = SaleOption(kind=MARKET, price_per_kg=20, quantity_kg=200, transport_cost=1000)
        self.assertAlmostEqual(break_even_loss(3000, alt), 0.0)

    def test_negative_means_never_better(self):
        alt = SaleOption(kind=MARKET, price_per_kg=15, quantity_kg=200, transport_cost=500)
        self.assertLess(break_even_loss(3000, alt), 0)

    def test_no_revenue(self):
        self.assertIsNone(break_even_loss(3000, SaleOption(kind=HOLD, price_per_kg=0, quantity_kg=200)))

    def test_sell_now_has_none(self):
        now = SaleOption(kind=NOW, price_per_kg=15, quantity_kg=200)
        result = evaluate(now, (0.1, 0.08), (0.0, 0.0), now.net, THRESHOLDS)
        self.assertIsNone(result.break_even_loss)


def result(kind: str, net_price: float, band: str, hours: int = 0) -> OptionResult:
    """An OptionResult with a given net (via price on 1 kg) and band."""
    return OptionResult(SaleOption(kind=kind, price_per_kg=net_price, quantity_kg=1, hours=hours), 0, 0, band, None)


class RecommendationTests(TestCase):
    def test_highest_net_among_not_unsafe(self):
        rec = recommend([result(NOW, 3000, SAFE), result(MARKET, 4600, TIGHT), result(HOLD, 5000, UNSAFE)])
        self.assertEqual(rec.index, 1)
        self.assertFalse(rec.all_unsafe)

    def test_tie_broken_by_lower_risk(self):
        rec = recommend([result(MARKET, 4000, TIGHT), result(HOLD, 4000, SAFE)])
        self.assertEqual(rec.index, 1)

    def test_all_unsafe_sells_now(self):
        rec = recommend([result(MARKET, 4600, UNSAFE, 3), result(NOW, 3000, UNSAFE), result(HOLD, 5000, UNSAFE, 12)])
        self.assertEqual(rec.index, 1)
        self.assertTrue(rec.all_unsafe)

    def test_all_unsafe_without_now_picks_quickest(self):
        rec = recommend([result(HOLD, 5000, UNSAFE, 12), result(MARKET, 4600, UNSAFE, 3)])
        self.assertEqual(rec.index, 1)
        self.assertTrue(rec.all_unsafe)

    def test_evaluate_band_uses_pessimistic_total(self):
        option = SaleOption(kind=MARKET, price_per_kg=26, quantity_kg=200, hours=3)
        res = evaluate(option, (0.5, 0.4), (0.15, 0.12), 3000, THRESHOLDS)
        self.assertAlmostEqual(res.used_pessimistic, 0.65)
        self.assertEqual(res.band, TIGHT)
