from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.dependencies import db_session
from reselling_core.db.models import ProductFamily

router = APIRouter()


@router.get("/families")
def list_families(db: Session = Depends(db_session)) -> list[dict]:
    families = db.scalars(select(ProductFamily).order_by(ProductFamily.name)).all()
    return [{"id": str(family.id), "slug": family.slug, "name": family.name, "active": family.active} for family in families]

