from decimal import Decimal

from reselling_core.domain.schemas import BenchmarkResult, NormalizedListing
from reselling_core.pricing import PricingEngine


def listing(price: str, family: str = "ps5_standard", variant: str = "base") -> NormalizedListing:
    return NormalizedListing(
        marketplace="EBAY",
        external_listing_id=price,
        url=f"https://example.test/{price}",
        title="PS5 Standard",
        product_family=family,
        variant=variant,
        condition_band="used",
        price=Decimal(price),
        shipping_cost=Decimal("10.00"),
        currency="EUR",
    )


def test_benchmark_uses_median_and_filters_outlier() -> None:
    engine = PricingEngine(resale_fee_rate=0.1325)
    listings = [listing(value) for value in ["390", "400", "405", "410", "415", "999"]]

    benchmark = engine.compute_benchmark(listings, "ps5_standard", "base", "used", "EUR")

    assert benchmark is not None
    assert benchmark.fair_value == Decimal("415.00")
    assert benchmark.outlier_count == 1


def test_deal_detection_requires_thresholds() -> None:
    engine = PricingEngine(resale_fee_rate=0.1325)
    candidate = listing("300")
    benchmark = BenchmarkResult(
        product_family="ps5_standard",
        variant="base",
        condition_band="used",
        currency="EUR",
        fair_value=Decimal("420.00"),
        low_expected=Decimal("390.00"),
        high_expected=Decimal("440.00"),
        comparable_count=10,
        outlier_count=0,
        confidence_score=1.0,
    )

    decision = engine.evaluate_deal(candidate, benchmark, match_confidence=0.9)

    assert decision.is_deal is True
    assert decision.discount_percent == Decimal("0.2619")
    assert decision.expected_margin == Decimal("54.35")

