from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.dependencies import db_session
from reselling_core.db.models import ProductFamily, ProductVariant, Watchlist, WatchlistItem
from reselling_core.domain.schemas import WatchlistCreate, WatchlistItemCreate

router = APIRouter()


@router.get("")
def list_watchlists(db: Session = Depends(db_session)) -> list[dict]:
    watchlists = db.scalars(select(Watchlist).order_by(Watchlist.created_at)).all()
    return [
        {
            "id": str(watchlist.id),
            "name": watchlist.name,
            "default_marketplace": watchlist.default_marketplace,
            "enabled": watchlist.enabled,
            "items": [
                {
                    "id": str(item.id),
                    "search_query": item.search_query,
                    "marketplace": item.marketplace,
                    "active": item.active,
                }
                for item in watchlist.items
            ],
        }
        for watchlist in watchlists
    ]


@router.post("")
def create_watchlist(payload: WatchlistCreate, db: Session = Depends(db_session)) -> dict:
    watchlist = Watchlist(**payload.model_dump())
    db.add(watchlist)
    db.commit()
    db.refresh(watchlist)
    return {"id": str(watchlist.id), "name": watchlist.name}


@router.post("/{watchlist_id}/items")
def create_watchlist_item(watchlist_id: str, payload: WatchlistItemCreate, db: Session = Depends(db_session)) -> dict:
    watchlist = db.get(Watchlist, watchlist_id)
    if watchlist is None:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    family = db.scalar(select(ProductFamily).where(ProductFamily.slug == payload.product_family)) if payload.product_family else None
    variant = (
        db.scalar(select(ProductVariant).where(ProductVariant.product_family_id == family.id, ProductVariant.slug == payload.variant))
        if family and payload.variant
        else None
    )
    item = WatchlistItem(
        watchlist_id=watchlist.id,
        product_family_id=family.id if family else None,
        product_variant_id=variant.id if variant else None,
        marketplace=payload.marketplace,
        search_query=payload.search_query,
        include_terms=payload.include_terms,
        exclude_terms=payload.exclude_terms,
        condition_bands=payload.condition_bands,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": str(item.id), "search_query": item.search_query}

