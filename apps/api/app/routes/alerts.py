from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from apps.api.app.dependencies import db_session
from reselling_core.alerts import TelegramAlertClient
from reselling_core.db.models import Alert

router = APIRouter()


@router.get("")
def list_alerts(db: Session = Depends(db_session)) -> list[dict]:
    alerts = db.scalars(select(Alert).order_by(desc(Alert.created_at)).limit(100)).all()
    return [
        {
            "id": str(alert.id),
            "listing_id": str(alert.listing_id),
            "discount_percent": str(alert.discount_percent),
            "expected_margin": str(alert.expected_margin),
            "confidence_score": str(alert.confidence_score),
            "reason": alert.reason,
            "status": alert.status,
        }
        for alert in alerts
    ]


@router.post("/test-telegram")
async def test_telegram() -> dict:
    client = TelegramAlertClient()
    response = await client.send_message("Reselling Deal Finder Telegram test alert")
    return {"ok": True, "telegram": response}
