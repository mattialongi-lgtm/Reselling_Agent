from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.app.routes import alerts, analysis, benchmarks, health, ingestion, listings, products, watchlists
from reselling_core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api_cors_origins or ["*"],
        allow_origin_regex=r"chrome-extension://.*",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(products.router, prefix="/products", tags=["products"])
    app.include_router(watchlists.router, prefix="/watchlists", tags=["watchlists"])
    app.include_router(ingestion.router, prefix="/ingestion", tags=["ingestion"])
    app.include_router(listings.router, prefix="/listings", tags=["listings"])
    app.include_router(analysis.router, prefix="/analysis", tags=["analysis"])
    app.include_router(benchmarks.router, prefix="/benchmarks", tags=["benchmarks"])
    app.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
    return app


app = create_app()
