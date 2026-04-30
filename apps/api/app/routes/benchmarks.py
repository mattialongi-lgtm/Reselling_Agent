from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from apps.api.app.dependencies import db_session
from reselling_core.db.models import Benchmark, ProductFamily, ProductVariant
from reselling_core.services import recompute_benchmarks

router = APIRouter()


@router.get("")
def list_benchmarks(db: Session = Depends(db_session)) -> list[dict]:
    rows = db.scalars(select(Benchmark).order_by(desc(Benchmark.computed_at)).limit(100)).all()
    return [_benchmark_response(db, benchmark) for benchmark in rows]


@router.post("/recompute")
def recompute(db: Session = Depends(db_session)) -> dict:
    created = recompute_benchmarks(db)
    return {"created": len(created), "benchmarks": [_benchmark_response(db, benchmark) for benchmark in created]}


def _benchmark_response(db: Session, benchmark: Benchmark) -> dict:
    family = db.get(ProductFamily, benchmark.product_family_id) if benchmark.product_family_id else None
    variant = db.get(ProductVariant, benchmark.product_variant_id) if benchmark.product_variant_id else None
    return {
        "id": str(benchmark.id),
        "product_family": family.slug if family else None,
        "variant": variant.slug if variant else None,
        "condition_band": benchmark.condition_band,
        "currency": benchmark.currency,
        "fair_value": str(benchmark.fair_value),
        "low_expected": str(benchmark.low_expected),
        "high_expected": str(benchmark.high_expected),
        "comparable_count": benchmark.comparable_count,
        "confidence_score": float(benchmark.confidence_score),
        "computed_at": benchmark.computed_at.isoformat(),
    }

