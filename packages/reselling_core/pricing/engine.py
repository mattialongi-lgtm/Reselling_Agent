from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from statistics import median

from reselling_core.config import get_settings
from reselling_core.domain.schemas import AlertDecision, AlertRuleInput, BenchmarkResult, NormalizedListing


class PricingEngine:
    """Explainable, robust pricing and deal detection engine."""

    def __init__(self, resale_fee_rate: float | None = None):
        settings = get_settings()
        self.resale_fee_rate = Decimal(str(resale_fee_rate if resale_fee_rate is not None else settings.resale_fee_rate))

    def compute_benchmark(
        self,
        listings: list[NormalizedListing],
        product_family: str,
        variant: str | None,
        condition_band: str,
        currency: str,
    ) -> BenchmarkResult | None:
        comparable_prices = [
            listing.total_acquisition_cost
            for listing in listings
            if listing.product_family == product_family
            and listing.condition_band == condition_band
            and (variant is None or listing.variant == variant)
            and listing.currency == currency
            and not listing.is_bundle
        ]
        if not comparable_prices:
            return None

        filtered, outlier_count = self._remove_iqr_outliers(comparable_prices)
        if not filtered:
            return None

        fair_value = self._money(Decimal(str(median(filtered))))
        low_expected = self._percentile(filtered, 0.25)
        high_expected = self._percentile(filtered, 0.75)
        confidence = min(1.0, len(filtered) / max(get_settings().minimum_comparable_count, 1))

        return BenchmarkResult(
            product_family=product_family,
            variant=variant,
            condition_band=condition_band,
            currency=currency,
            fair_value=fair_value,
            low_expected=low_expected,
            high_expected=high_expected,
            comparable_count=len(filtered),
            outlier_count=outlier_count,
            confidence_score=round(confidence, 4),
        )

    def evaluate_deal(
        self,
        listing: NormalizedListing,
        benchmark: BenchmarkResult,
        match_confidence: float,
        rule: AlertRuleInput | None = None,
    ) -> AlertDecision:
        rule = rule or AlertRuleInput()
        if benchmark.fair_value <= 0:
            return AlertDecision(
                is_deal=False,
                discount_percent=Decimal("0"),
                expected_margin=Decimal("0"),
                confidence_score=match_confidence,
                reasons=["Benchmark fair value is not positive"],
            )

        total_cost = listing.total_acquisition_cost
        discount_percent = self._ratio((benchmark.fair_value - total_cost) / benchmark.fair_value)
        net_resale_value = benchmark.fair_value * (Decimal("1") - self.resale_fee_rate)
        expected_margin = self._money(net_resale_value - total_cost)

        failures: list[str] = []
        if discount_percent < rule.minimum_discount_percent:
            failures.append(f"Discount {discount_percent:.2%} below threshold {rule.minimum_discount_percent:.2%}")
        if benchmark.comparable_count < rule.minimum_comparable_count:
            failures.append(f"Only {benchmark.comparable_count} comparables; need {rule.minimum_comparable_count}")
        if match_confidence < rule.minimum_confidence_score:
            failures.append(f"Match confidence {match_confidence:.2f} below threshold {rule.minimum_confidence_score:.2f}")
        if expected_margin < rule.minimum_expected_margin:
            failures.append(f"Expected margin {expected_margin} below threshold {rule.minimum_expected_margin}")

        reasons = failures or [
            f"Discount {discount_percent:.2%} meets threshold",
            f"Expected margin {expected_margin} after estimated fees",
            f"{benchmark.comparable_count} comparables support benchmark",
        ]
        return AlertDecision(
            is_deal=not failures,
            discount_percent=discount_percent,
            expected_margin=expected_margin,
            confidence_score=match_confidence,
            reasons=reasons,
        )

    def score(self, decision: AlertDecision | None, match_confidence: float) -> int:
        if decision is None:
            return int(match_confidence * 35)
        discount_points = max(0, min(45, int(decision.discount_percent * Decimal("180"))))
        margin_points = max(0, min(35, int(decision.expected_margin / Decimal("3"))))
        confidence_points = int(match_confidence * 20)
        return max(0, min(100, discount_points + margin_points + confidence_points))

    def _remove_iqr_outliers(self, values: list[Decimal]) -> tuple[list[Decimal], int]:
        if len(values) < 4:
            return values, 0
        sorted_values = sorted(values)
        q1 = self._percentile(sorted_values, 0.25)
        q3 = self._percentile(sorted_values, 0.75)
        iqr = q3 - q1
        lower = q1 - (iqr * Decimal("1.5"))
        upper = q3 + (iqr * Decimal("1.5"))
        filtered = [value for value in sorted_values if lower <= value <= upper]
        return filtered, len(values) - len(filtered)

    def _percentile(self, values: list[Decimal], percentile: float) -> Decimal:
        if not values:
            return Decimal("0")
        sorted_values = sorted(values)
        position = (len(sorted_values) - 1) * Decimal(str(percentile))
        lower = int(position)
        upper = min(lower + 1, len(sorted_values) - 1)
        fraction = position - lower
        result = sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * fraction
        return self._money(result)

    def _money(self, value: Decimal) -> Decimal:
        return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _ratio(self, value: Decimal) -> Decimal:
        return Decimal(value).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

