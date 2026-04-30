from __future__ import annotations

import logging
import signal
import time

from apscheduler.schedulers.background import BackgroundScheduler

from apps.worker.worker.jobs import run_alert_job, run_benchmark_job, run_ingestion_job, seed_database
from reselling_core.config import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    settings = get_settings()
    seed_database()
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(run_ingestion_job, "interval", minutes=settings.worker_interval_minutes, id="ingest-ebay")
    scheduler.add_job(run_benchmark_job, "interval", minutes=settings.worker_interval_minutes, id="benchmarks")
    scheduler.add_job(run_alert_job, "interval", minutes=settings.worker_interval_minutes, id="alerts")
    scheduler.start()
    logger.info("Worker started with %s minute interval", settings.worker_interval_minutes)

    should_stop = False

    def _stop(_signum, _frame):
        nonlocal should_stop
        should_stop = True

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    while not should_stop:
        time.sleep(1)
    scheduler.shutdown()


if __name__ == "__main__":
    main()
