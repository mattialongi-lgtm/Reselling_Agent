from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from apps.api.app.dependencies import db_session
from reselling_core.domain.schemas import AnalyzeListingRequest, AnalyzeUrlRequest, NormalizedListing
from reselling_core.services import analyze_listing

router = APIRouter()


@router.post("/analyze-url")
def analyze_url(payload: AnalyzeUrlRequest, db: Session = Depends(db_session)) -> dict:
    listing = NormalizedListing(
        marketplace="EBAY" if "ebay." in str(payload.url).lower() else "UNKNOWN",
        external_listing_id=str(payload.url),
        url=str(payload.url),
        title=payload.title or str(payload.url),
        price=payload.price or Decimal("0.00"),
        shipping_cost=payload.shipping or Decimal("0.00"),
        currency=payload.currency or "EUR",
    )
    return analyze_listing(db, listing).model_dump(mode="json")


@router.post("/analyze-listing")
def analyze_listing_payload(payload: AnalyzeListingRequest, db: Session = Depends(db_session)) -> dict:
    listing = NormalizedListing(**payload.model_dump())
    return analyze_listing(db, listing).model_dump(mode="json")

