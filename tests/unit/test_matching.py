from reselling_core.matching import RuleBasedMatcher


def test_matches_ps5_slim_digital() -> None:
    result = RuleBasedMatcher().match("Sony PlayStation 5 Slim Digital Edition console boxed")

    assert result.product_family == "ps5_slim_digital"
    assert result.variant == "base"
    assert result.condition_band == "unknown"
    assert result.confidence_score >= 0.7


def test_rejects_for_parts_listing() -> None:
    result = RuleBasedMatcher().match("PS5 console broken for parts repair only")

    assert result.is_rejected is True
    assert result.confidence_score < 0.7
    assert any("Rejected" in reason for reason in result.reasons)


def test_matches_dualsense_color() -> None:
    result = RuleBasedMatcher().match("PlayStation DualSense wireless controller Midnight Black used")

    assert result.product_family == "dualsense"
    assert result.variant == "black"
    assert result.condition_band == "used"

