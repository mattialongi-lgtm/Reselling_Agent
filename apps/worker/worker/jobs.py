from __future__ import annotations

import asyncio

from reselling_core.db import session_scope
from reselling_core.db.seed import seed_defaults
from reselling_core.services import detect_alerts, ingest_enabled_watchlist_items, recompute_benchmarks


def seed_database() -> None:
    with session_scope() as db:
        seed_defaults(db)


def run_ingestion_job(limit: int = 50) -> None:
    async def _run() -> None:
        with session_scope() as db:
            await ingest_enabled_watchlist_items(db, limit=limit)

    asyncio.run(_run())


def run_benchmark_job() -> None:
    with session_scope() as db:
        recompute_benchmarks(db)


def run_alert_job() -> None:
    with session_scope() as db:
        detect_alerts(db)


def run_full_cycle() -> None:
    run_ingestion_job()
    run_benchmark_job()
    run_alert_job()

