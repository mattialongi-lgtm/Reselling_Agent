from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class SellerInfo(BaseModel):
    username: str | None = None
    feedback_score: int | None = None
    feedback_percentage: str | None = None


class NormalizedListing(BaseModel):
    marketplace: str
    external_listing_id: str
    url: str
    title: str
    description: str | None = None
    product_family: str | None = None
    variant: str | None = None
    condition: str | None = None
    condition_band: str = "unknown"
    is_bundle: bool = False
    bundle_flags: list[str] = Field(default_factory=list)
    included_accessories: list[str] = Field(default_factory=list)
    price: Decimal
    shipping_cost: Decimal = Decimal("0.00")
    currency: str = "EUR"
    seller: SellerInfo = Field(default_factory=SellerInfo)
    listing_started_at: datetime | None = None
    image_urls: list[str] = Field(default_factory=list)
    raw: dict[str, Any] = Field(default_factory=dict)

    @property
    def total_acquisition_cost(self) -> Decimal:
        return self.price + self.shipping_cost


class MatchResult(BaseModel):
    product_family: str | None
    variant: str | None
    condition_band: str
    is_rejected: bool = False
    is_bundle: bool = False
    bundle_flags: list[str] = Field(default_factory=list)
    included_accessories: list[str] = Field(default_factory=list)
    confidence_score: float
    reasons: list[str] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)


class BenchmarkResult(BaseModel):
    product_family: str
    variant: str | None = None
    condition_band: str
    currency: str
    fair_value: Decimal
    low_expected: Decimal
    high_expected: Decimal
    comparable_count: int
    outlier_count: int
    confidence_score: float
    method: str = "median_iqr_v1"


class AlertRuleInput(BaseModel):
    minimum_discount_percent: Decimal = Decimal("0.18")
    minimum_comparable_count: int = 8
    minimum_confidence_score: float = 0.7
    minimum_expected_margin: Decimal = Decimal("25.00")


class AlertDecision(BaseModel):
    is_deal: bool
    discount_percent: Decimal
    expected_margin: Decimal
    confidence_score: float
    reasons: list[str] = Field(default_factory=list)


class DealAnalysis(BaseModel):
    listing: NormalizedListing
    match: MatchResult
    benchmark: BenchmarkResult | None = None
    decision: AlertDecision | None = None
    score: int = 0


class AnalyzeUrlRequest(BaseModel):
    url: HttpUrl | str
    title: str | None = None
    price: Decimal | None = None
    shipping: Decimal | None = Decimal("0.00")
    currency: str | None = "EUR"


class AnalyzeListingRequest(BaseModel):
    marketplace: str = "EBAY"
    external_listing_id: str = "manual"
    url: str
    title: str
    description: str | None = None
    price: Decimal
    shipping_cost: Decimal = Decimal("0.00")
    currency: str = "EUR"
    condition: str | None = None


class IngestionRequest(BaseModel):
    query: str | None = None
    limit: int = Field(default=50, ge=1, le=200)


class WatchlistCreate(BaseModel):
    name: str
    default_marketplace: str = "EBAY_IT"
    enabled: bool = True


class WatchlistItemCreate(BaseModel):
    search_query: str
    product_family: str | None = None
    variant: str | None = None
    marketplace: str = "EBAY_IT"
    include_terms: list[str] = Field(default_factory=list)
    exclude_terms: list[str] = Field(default_factory=list)
    condition_bands: list[Literal["new", "used", "refurbished", "unknown"]] = Field(default_factory=list)


class OrmModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

