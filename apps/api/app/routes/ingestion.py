from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from apps.api.app.dependencies import db_session
from reselling_core.domain.schemas import IngestionRequest
from reselling_core.services import ingest_ebay_query, ingest_enabled_watchlist_items

router = APIRouter()


@router.post("/run")
async def run_ingestion(payload: IngestionRequest, db: Session = Depends(db_session)) -> dict:
    if payload.query:
        run = await ingest_ebay_query(db, payload.query, payload.limit)
        return {"runs": [{"id": str(run.id), "status": run.status, "seen": run.listings_seen, "stored": run.listings_stored}]}
    runs = await ingest_enabled_watchlist_items(db, payload.limit)
    return {"runs": [{"id": str(run.id), "query": run.query, "status": run.status, "seen": run.listings_seen} for run in runs]}

