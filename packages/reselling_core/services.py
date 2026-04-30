from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Iterable

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from reselling_core.config import get_settings
from reselling_core.db.base import utc_now
from reselling_core.db.models import (
    Alert,
    AlertRule,
    Benchmark,
    ComparableCluster,
    IngestionRun,
    ListingClusterMember,
    ListingSnapshot,
    MarketplaceListing,
    ProductFamily,
    ProductVariant,
    WatchlistItem,
)
from reselling_core.domain.schemas import AlertRuleInput, BenchmarkResult, DealAnalysis, NormalizedListing
from reselling_core.marketplaces import EbayBrowseAdapter
from reselling_core.matching import RuleBasedMatcher
from reselling_core.normalization import payload_hash
from reselling_core.pricing import PricingEngine


async def ingest_ebay_query(db: Session, query: str, limit: int = 50) -> IngestionRun:
    run = IngestionRun(marketplace="EBAY", query=query, status="running")
    db.add(run)
    db.commit()
    db.refresh(run)
    adapter = EbayBrowseAdapter()
    try:
        listings = await adapter.search(query=query, limit=limit)
        stored = store_normalized_listings(db, listings)
        run.status = "succeeded"
        run.listings_seen = len(listings)
        run.listings_stored = stored
    except Exception as exc:
        run.status = "failed"
        run.error = str(exc)
        raise
    finally:
        run.finished_at = utc_now()
        db.commit()
    return run


async def ingest_enabled_watchlist_items(db: Session, limit: int = 50) -> list[IngestionRun]:
    items = db.scalars(select(WatchlistItem).where(WatchlistItem.active.is_(True))).all()
    runs = []
    for item in items:
        runs.append(await ingest_ebay_query(db, item.search_query, limit=limit))
    return runs


def store_normalized_listings(db: Session, listings: Iterable[NormalizedListing]) -> int:
    stored = 0
    matcher = RuleBasedMatcher()
    for listing in listings:
        if not listing.external_listing_id:
            continue
        family = _family_by_slug(db, listing.product_family)
        variant = _variant_by_slug(db, family, listing.variant)
        existing = db.scalar(
            select(MarketplaceListing).where(
                MarketplaceListing.marketplace == listing.marketplace,
                MarketplaceListing.external_listing_id == listing.external_listing_id,
            )
        )
        if existing is None:
            existing = MarketplaceListing(
                marketplace=listing.marketplace,
                external_listing_id=listing.external_listing_id,
                url=listing.url,
                seller_username=listing.seller.username,
                seller_feedback_score=listing.seller.feedback_score,
                seller_feedback_percentage=listing.seller.feedback_percentage,
            )
            db.add(existing)
            db.flush()
        else:
            existing.last_seen_at = utc_now()
            existing.url = listing.url

        match = matcher.match(listing.title, listing.description, listing.condition)
        snapshot = ListingSnapshot(
            listing_id=existing.id,
            product_family_id=family.id if family else None,
            product_variant_id=variant.id if variant else None,
            title=listing.title,
            description=listing.description,
            price=listing.price,
            shipping_cost=listing.shipping_cost,
            total_acquisition_cost=listing.total_acquisition_cost,
            currency=listing.currency,
            condition=listing.condition,
            condition_band=match.condition_band,
            is_bundle=match.is_bundle,
            bundle_flags=match.bundle_flags,
            included_accessories=match.included_accessories,
            normalized_attributes=match.attributes,
            image_urls=listing.image_urls,
            listing_started_at=listing.listing_started_at,
            raw_payload_hash=payload_hash(listing.raw),
            raw_payload=listing.raw,
        )
        db.add(snapshot)
        db.flush()
        cluster = ensure_cluster(db, family, variant, match.condition_band, listing.included_accessories)
        db.add(
            ListingClusterMember(
                listing_snapshot_id=snapshot.id,
                comparable_cluster_id=cluster.id,
                confidence_score=Decimal(str(match.confidence_score)),
                match_reasons=match.reasons,
            )
        )
        stored += 1
    db.commit()
    return stored


def ensure_cluster(
    db: Session,
    family: ProductFamily | None,
    variant: ProductVariant | None,
    condition_band: str,
    accessories: list[str],
) -> ComparableCluster:
    accessory_profile = "+".join(sorted(accessories)) if accessories else "base"
    key = f"{family.slug if family else 'unknown'}:{variant.slug if variant else 'unknown'}:{condition_band}:{accessory_profile}"
    cluster = db.scalar(select(ComparableCluster).where(ComparableCluster.cluster_key == key))
    if cluster is None:
        cluster = ComparableCluster(
            cluster_key=key,
            product_family_id=family.id if family else None,
            product_variant_id=variant.id if variant else None,
            condition_band=condition_band,
            accessory_profile=accessory_profile,
        )
        db.add(cluster)
        db.flush()
    return cluster


def recompute_benchmarks(db: Session) -> list[Benchmark]:
    settings = get_settings()
    cutoff = datetime.now(timezone.utc) - timedelta(days=settings.benchmark_window_days)
    rows = db.execute(
        select(
            ListingSnapshot.product_family_id,
            ListingSnapshot.product_variant_id,
            ListingSnapshot.condition_band,
            ListingSnapshot.currency,
        )
        .where(ListingSnapshot.observed_at >= cutoff)
        .where(ListingSnapshot.product_family_id.is_not(None))
        .group_by(
            ListingSnapshot.product_family_id,
            ListingSnapshot.product_variant_id,
            ListingSnapshot.condition_band,
            ListingSnapshot.currency,
        )
    ).all()
    created: list[Benchmark] = []
    engine = PricingEngine()
    for family_id, variant_id, condition_band, currency in rows:
        snapshots = db.scalars(
            select(ListingSnapshot)
            .where(ListingSnapshot.product_family_id == family_id)
            .where(ListingSnapshot.product_variant_id == variant_id)
            .where(ListingSnapshot.condition_band == condition_band)
            .where(ListingSnapshot.currency == currency)
            .where(ListingSnapshot.observed_at >= cutoff)
        ).all()
        family = db.get(ProductFamily, family_id)
        variant = db.get(ProductVariant, variant_id) if variant_id else None
        normalized = [_snapshot_to_listing(snapshot, family, variant) for snapshot in snapshots]
        result = engine.compute_benchmark(
            normalized,
            product_family=family.slug,
            variant=variant.slug if variant else None,
            condition_band=condition_band,
            currency=currency,
        )
        if result is None:
            continue
        benchmark = Benchmark(
            product_family_id=family_id,
            product_variant_id=variant_id,
            condition_band=condition_band,
            currency=currency,
            fair_value=result.fair_value,
            low_expected=result.low_expected,
            high_expected=result.high_expected,
            comparable_count=result.comparable_count,
            outlier_count=result.outlier_count,
            window_days=settings.benchmark_window_days,
            confidence_score=Decimal(str(result.confidence_score)),
            method=result.method,
        )
        db.add(benchmark)
        created.append(benchmark)
    db.commit()
    return created


def analyze_listing(db: Session, listing: NormalizedListing) -> DealAnalysis:
    matcher = RuleBasedMatcher()
    match = matcher.match(listing.title, listing.description, listing.condition)
    listing.product_family = match.product_family
    listing.variant = match.variant
    listing.condition_band = match.condition_band
    listing.is_bundle = match.is_bundle
    listing.bundle_flags = match.bundle_flags
    listing.included_accessories = match.included_accessories

    benchmark_model = latest_benchmark(db, match.product_family, match.variant, match.condition_band, listing.currency)
    benchmark = _benchmark_model_to_result(db, benchmark_model) if benchmark_model else None
    pricing = PricingEngine()
    decision = pricing.evaluate_deal(listing, benchmark, match.confidence_score) if benchmark else None
    return DealAnalysis(
        listing=listing,
        match=match,
        benchmark=benchmark,
        decision=decision,
        score=pricing.score(decision, match.confidence_score),
    )


def detect_alerts(db: Session) -> list[Alert]:
    pricing = PricingEngine()
    alerts: list[Alert] = []
    rules = db.scalars(select(AlertRule).where(AlertRule.enabled.is_(True))).all()
    snapshots = db.scalars(select(ListingSnapshot).order_by(desc(ListingSnapshot.observed_at)).limit(500)).all()
    for snapshot in snapshots:
        family = db.get(ProductFamily, snapshot.product_family_id) if snapshot.product_family_id else None
        variant = db.get(ProductVariant, snapshot.product_variant_id) if snapshot.product_variant_id else None
        if not family:
            continue
        benchmark_model = latest_benchmark(db, family.slug, variant.slug if variant else None, snapshot.condition_band, snapshot.currency)
        if benchmark_model is None:
            continue
        benchmark = _benchmark_model_to_result(db, benchmark_model)
        listing = _snapshot_to_listing(snapshot, family, variant)
        for rule in rules:
            rule_input = AlertRuleInput(
                minimum_discount_percent=rule.minimum_discount_percent,
                minimum_comparable_count=rule.minimum_comparable_count,
                minimum_confidence_score=float(rule.minimum_confidence_score),
                minimum_expected_margin=rule.minimum_expected_margin,
            )
            member = db.scalar(select(ListingClusterMember).where(ListingClusterMember.listing_snapshot_id == snapshot.id))
            confidence = float(member.confidence_score) if member else 0.5
            decision = pricing.evaluate_deal(listing, benchmark, confidence, rule_input)
            if not decision.is_deal:
                continue
            existing_alert = db.scalar(
                select(Alert).where(Alert.listing_id == snapshot.listing_id, Alert.alert_rule_id == rule.id)
            )
            if existing_alert is not None:
                continue
            alert = Alert(
                listing_id=snapshot.listing_id,
                listing_snapshot_id=snapshot.id,
                benchmark_id=benchmark_model.id,
                alert_rule_id=rule.id,
                discount_percent=decision.discount_percent,
                expected_margin=decision.expected_margin,
                confidence_score=Decimal(str(decision.confidence_score)),
                reason="; ".join(decision.reasons),
            )
            db.add(alert)
            db.flush()
            alerts.append(alert)
    db.commit()
    return alerts


def latest_benchmark(
    db: Session, family_slug: str | None, variant_slug: str | None, condition_band: str, currency: str
) -> Benchmark | None:
    if family_slug is None:
        return None
    family = _family_by_slug(db, family_slug)
    variant = _variant_by_slug(db, family, variant_slug)
    if family is None:
        return None
    query = (
        select(Benchmark)
        .where(Benchmark.product_family_id == family.id)
        .where(Benchmark.product_variant_id == (variant.id if variant else None))
        .where(Benchmark.condition_band == condition_band)
        .where(Benchmark.currency == currency)
        .order_by(desc(Benchmark.computed_at))
    )
    return db.scalar(query)


def _snapshot_to_listing(snapshot: ListingSnapshot, family: ProductFamily | None, variant: ProductVariant | None) -> NormalizedListing:
    listing = snapshot.listing
    return NormalizedListing(
        marketplace=listing.marketplace,
        external_listing_id=listing.external_listing_id,
        url=listing.url,
        title=snapshot.title,
        description=snapshot.description,
        product_family=family.slug if family else None,
        variant=variant.slug if variant else None,
        condition=snapshot.condition,
        condition_band=snapshot.condition_band,
        is_bundle=snapshot.is_bundle,
        bundle_flags=snapshot.bundle_flags,
        included_accessories=snapshot.included_accessories,
        price=snapshot.price,
        shipping_cost=snapshot.shipping_cost,
        currency=snapshot.currency,
        listing_started_at=snapshot.listing_started_at,
        image_urls=snapshot.image_urls,
        raw=snapshot.raw_payload,
    )


def _benchmark_model_to_result(db: Session, benchmark: Benchmark) -> BenchmarkResult:
    family = db.get(ProductFamily, benchmark.product_family_id) if benchmark.product_family_id else None
    variant = db.get(ProductVariant, benchmark.product_variant_id) if benchmark.product_variant_id else None
    return BenchmarkResult(
        product_family=family.slug if family else "unknown",
        variant=variant.slug if variant else None,
        condition_band=benchmark.condition_band,
        currency=benchmark.currency,
        fair_value=benchmark.fair_value,
        low_expected=benchmark.low_expected,
        high_expected=benchmark.high_expected,
        comparable_count=benchmark.comparable_count,
        outlier_count=benchmark.outlier_count,
        confidence_score=float(benchmark.confidence_score),
        method=benchmark.method,
    )


def _family_by_slug(db: Session, slug: str | None) -> ProductFamily | None:
    if not slug:
        return None
    return db.scalar(select(ProductFamily).where(ProductFamily.slug == slug))


def _variant_by_slug(db: Session, family: ProductFamily | None, slug: str | None) -> ProductVariant | None:
    if not family or not slug:
        return None
    return db.scalar(select(ProductVariant).where(ProductVariant.product_family_id == family.id, ProductVariant.slug == slug))
