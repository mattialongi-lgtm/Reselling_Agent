from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from apps.api.app.dependencies import db_session
from reselling_core.db.models import ListingSnapshot, MarketplaceListing, ProductFamily, ProductVariant

router = APIRouter()


@router.get("")
def list_listings(product_family: str | None = None, marketplace: str | None = None, db: Session = Depends(db_session)) -> list[dict]:
    query = select(ListingSnapshot).join(MarketplaceListing).order_by(desc(ListingSnapshot.observed_at)).limit(100)
    if marketplace:
        query = query.where(MarketplaceListing.marketplace == marketplace)
    if product_family:
        family = db.scalar(select(ProductFamily).where(ProductFamily.slug == product_family))
        query = query.where(ListingSnapshot.product_family_id == (family.id if family else None))
    snapshots = db.scalars(query).all()
    return [_snapshot_response(db, snapshot) for snapshot in snapshots]


@router.get("/{listing_id}")
def get_listing(listing_id: str, db: Session = Depends(db_session)) -> dict:
    listing = db.get(MarketplaceListing, listing_id)
    if listing is None:
        raise HTTPException(status_code=404, detail="Listing not found")
    snapshot = db.scalar(
        select(ListingSnapshot).where(ListingSnapshot.listing_id == listing.id).order_by(desc(ListingSnapshot.observed_at))
    )
    if snapshot is None:
        raise HTTPException(status_code=404, detail="Listing has no snapshots")
    return _snapshot_response(db, snapshot)


def _snapshot_response(db: Session, snapshot: ListingSnapshot) -> dict:
    family = db.get(ProductFamily, snapshot.product_family_id) if snapshot.product_family_id else None
    variant = db.get(ProductVariant, snapshot.product_variant_id) if snapshot.product_variant_id else None
    return {
        "id": str(snapshot.listing.id),
        "snapshot_id": str(snapshot.id),
        "marketplace": snapshot.listing.marketplace,
        "external_listing_id": snapshot.listing.external_listing_id,
        "url": snapshot.listing.url,
        "title": snapshot.title,
        "product_family": family.slug if family else None,
        "variant": variant.slug if variant else None,
        "condition_band": snapshot.condition_band,
        "price": str(snapshot.price),
        "shipping_cost": str(snapshot.shipping_cost),
        "total_acquisition_cost": str(snapshot.total_acquisition_cost),
        "currency": snapshot.currency,
        "observed_at": snapshot.observed_at.isoformat(),
    }

