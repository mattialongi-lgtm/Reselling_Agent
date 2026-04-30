# Pricing Logic

The MVP uses deterministic comparable pricing.

Formula inputs:

- `acquisition_cost = item_price + shipping_cost`
- `net_resale_value = fair_value * (1 - resale_fee_rate)`
- `expected_margin = net_resale_value - acquisition_cost`
- `discount_percent = (fair_value - acquisition_cost) / fair_value`

Benchmarking:

- Group by product family, variant, condition band, and currency.
- Use rolling 30-day snapshots by default.
- Remove IQR outliers when at least four comparables exist.
- Use median as fair value.
- Use 25th and 75th percentiles as expected low/high range.

Deal detection:

- Discount must exceed the configured threshold.
- Benchmark comparable count must meet the minimum.
- Match confidence must meet the minimum.
- Expected margin must meet the minimum.

LLMs must not predict price from scratch. They can be added later for messy extraction or suspicious-listing classification.
