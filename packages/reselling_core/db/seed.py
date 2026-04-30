from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from reselling_core.domain.constants import DEFAULT_WATCHLIST_QUERIES, PRODUCT_FAMILIES
from reselling_core.db.models import AlertRule, ProductFamily, ProductVariant, Watchlist, WatchlistItem


def seed_defaults(db: Session, default_marketplace: str = "EBAY_IT") -> None:
    families: dict[str, ProductFamily] = {}
    for slug, name in PRODUCT_FAMILIES.items():
        family = db.scalar(select(ProductFamily).where(ProductFamily.slug == slug))
        if family is None:
            family = ProductFamily(slug=slug, name=name)
            db.add(family)
            db.flush()
        families[slug] = family
        _ensure_variant(db, family, "base", "Base")

    watchlist = db.scalar(select(Watchlist).where(Watchlist.name == "PlayStation MVP Watchlist"))
    if watchlist is None:
        watchlist = Watchlist(name="PlayStation MVP Watchlist", default_marketplace=default_marketplace)
        db.add(watchlist)
        db.flush()

    for family_slug, query in DEFAULT_WATCHLIST_QUERIES:
        exists = db.scalar(select(WatchlistItem).where(WatchlistItem.watchlist_id == watchlist.id, WatchlistItem.search_query == query))
        if exists is None:
            db.add(
                WatchlistItem(
                    watchlist_id=watchlist.id,
                    product_family_id=families[family_slug].id,
                    marketplace=default_marketplace,
                    search_query=query,
                    exclude_terms=["broken", "faulty", "for parts", "account"],
                    condition_bands=["new", "used", "refurbished", "unknown"],
                )
            )

    rule = db.scalar(select(AlertRule).where(AlertRule.name == "Default MVP Deal Rule"))
    if rule is None:
        db.add(
            AlertRule(
                name="Default MVP Deal Rule",
                minimum_discount_percent=Decimal("0.18"),
                minimum_comparable_count=8,
                minimum_confidence_score=Decimal("0.70"),
                minimum_expected_margin=Decimal("25.00"),
                channels=["telegram"],
            )
        )


def _ensure_variant(db: Session, family: ProductFamily, slug: str, name: str) -> None:
    variant = db.scalar(select(ProductVariant).where(ProductVariant.product_family_id == family.id, ProductVariant.slug == slug))
    if variant is None:
        db.add(ProductVariant(product_family_id=family.id, slug=slug, name=name))

