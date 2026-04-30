from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from reselling_core.db.base import Base, TimestampMixin, UUIDMixin, utc_now

JSONType = JSON().with_variant(JSONB, "postgresql")


class ProductFamily(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "product_families"

    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    variants: Mapped[list["ProductVariant"]] = relationship(back_populates="family")


class ProductVariant(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "product_variants"

    product_family_id = mapped_column(ForeignKey("product_families.id"), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    attributes: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    family: Mapped[ProductFamily] = relationship(back_populates="variants")

    __table_args__ = (UniqueConstraint("product_family_id", "slug", name="uq_product_variant_family_slug"),)


class Watchlist(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "watchlists"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    default_marketplace: Mapped[str] = mapped_column(String(40), default="EBAY_IT", nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    items: Mapped[list["WatchlistItem"]] = relationship(back_populates="watchlist")


class WatchlistItem(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "watchlist_items"

    watchlist_id = mapped_column(ForeignKey("watchlists.id"), nullable=False, index=True)
    product_family_id = mapped_column(ForeignKey("product_families.id"), nullable=True, index=True)
    product_variant_id = mapped_column(ForeignKey("product_variants.id"), nullable=True, index=True)
    marketplace: Mapped[str] = mapped_column(String(40), default="EBAY_IT", nullable=False)
    search_query: Mapped[str] = mapped_column(String(240), nullable=False)
    include_terms: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    exclude_terms: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    condition_bands: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    watchlist: Mapped[Watchlist] = relationship(back_populates="items")
    family: Mapped[ProductFamily | None] = relationship()
    variant: Mapped[ProductVariant | None] = relationship()


class MarketplaceListing(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "marketplace_listings"

    marketplace: Mapped[str] = mapped_column(String(40), nullable=False)
    external_listing_id: Mapped[str] = mapped_column(String(180), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False)
    seller_username: Mapped[str | None] = mapped_column(String(180), nullable=True)
    seller_feedback_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seller_feedback_percentage: Mapped[str | None] = mapped_column(String(40), nullable=True)

    snapshots: Mapped[list["ListingSnapshot"]] = relationship(back_populates="listing")

    __table_args__ = (UniqueConstraint("marketplace", "external_listing_id", name="uq_marketplace_listing_external"),)


class ListingSnapshot(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "listing_snapshots"

    listing_id = mapped_column(ForeignKey("marketplace_listings.id"), nullable=False, index=True)
    product_family_id = mapped_column(ForeignKey("product_families.id"), nullable=True, index=True)
    product_variant_id = mapped_column(ForeignKey("product_variants.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    shipping_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    total_acquisition_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    condition: Mapped[str | None] = mapped_column(String(120), nullable=True)
    condition_band: Mapped[str] = mapped_column(String(40), default="unknown", nullable=False)
    is_bundle: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    bundle_flags: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    included_accessories: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    normalized_attributes: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    image_urls: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    listing_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    raw_payload_hash: Mapped[str] = mapped_column(String(80), nullable=False)
    raw_payload: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)

    listing: Mapped[MarketplaceListing] = relationship(back_populates="snapshots")
    family: Mapped[ProductFamily | None] = relationship()
    variant: Mapped[ProductVariant | None] = relationship()

    __table_args__ = (
        Index("ix_snapshot_family_variant_condition_observed", "product_family_id", "product_variant_id", "condition_band", "observed_at"),
    )


class ComparableCluster(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "comparable_clusters"

    cluster_key: Mapped[str] = mapped_column(String(240), unique=True, nullable=False, index=True)
    product_family_id = mapped_column(ForeignKey("product_families.id"), nullable=True, index=True)
    product_variant_id = mapped_column(ForeignKey("product_variants.id"), nullable=True, index=True)
    condition_band: Mapped[str] = mapped_column(String(40), nullable=False)
    accessory_profile: Mapped[str] = mapped_column(String(180), default="base", nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)


class ListingClusterMember(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "listing_cluster_members"

    listing_snapshot_id = mapped_column(ForeignKey("listing_snapshots.id"), nullable=False, index=True)
    comparable_cluster_id = mapped_column(ForeignKey("comparable_clusters.id"), nullable=False, index=True)
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    parser_version: Mapped[str] = mapped_column(String(40), default="rules-v1", nullable=False)
    match_reasons: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)

    __table_args__ = (UniqueConstraint("listing_snapshot_id", "comparable_cluster_id", name="uq_listing_cluster_member"),)


class Benchmark(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "benchmarks"

    product_family_id = mapped_column(ForeignKey("product_families.id"), nullable=True, index=True)
    product_variant_id = mapped_column(ForeignKey("product_variants.id"), nullable=True, index=True)
    comparable_cluster_id = mapped_column(ForeignKey("comparable_clusters.id"), nullable=True, index=True)
    condition_band: Mapped[str] = mapped_column(String(40), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    fair_value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    low_expected: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    high_expected: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    comparable_count: Mapped[int] = mapped_column(Integer, nullable=False)
    outlier_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    window_days: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    method: Mapped[str] = mapped_column(String(80), default="median_iqr_v1", nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        Index("ix_benchmark_family_variant_condition_computed", "product_family_id", "product_variant_id", "condition_band", "computed_at"),
    )


class AlertRule(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "alert_rules"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    product_family_id = mapped_column(ForeignKey("product_families.id"), nullable=True, index=True)
    product_variant_id = mapped_column(ForeignKey("product_variants.id"), nullable=True, index=True)
    minimum_discount_percent: Mapped[Decimal] = mapped_column(Numeric(6, 4), default=Decimal("0.18"), nullable=False)
    minimum_comparable_count: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    minimum_confidence_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), default=Decimal("0.70"), nullable=False)
    minimum_expected_margin: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("25.00"), nullable=False)
    channels: Mapped[list[str]] = mapped_column(JSONType, default=lambda: ["telegram"], nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Alert(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "alerts"

    listing_id = mapped_column(ForeignKey("marketplace_listings.id"), nullable=False, index=True)
    listing_snapshot_id = mapped_column(ForeignKey("listing_snapshots.id"), nullable=False, index=True)
    benchmark_id = mapped_column(ForeignKey("benchmarks.id"), nullable=True, index=True)
    alert_rule_id = mapped_column(ForeignKey("alert_rules.id"), nullable=False, index=True)
    discount_percent: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False)
    expected_margin: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)

    __table_args__ = (UniqueConstraint("listing_id", "alert_rule_id", name="uq_alert_listing_rule"),)


class AlertDelivery(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "alert_deliveries"

    alert_id = mapped_column(ForeignKey("alerts.id"), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    response_payload: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class IngestionRun(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "ingestion_runs"

    marketplace: Mapped[str] = mapped_column(String(40), nullable=False)
    query: Mapped[str] = mapped_column(String(240), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="running", nullable=False)
    listings_seen: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    listings_stored: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
