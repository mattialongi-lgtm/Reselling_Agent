# Reselling Deal Finder MVP

Local-first MVP for PlayStation and gaming-tech resale intelligence. It ingests active eBay listings through the official Browse API, normalizes listings, computes robust comparable benchmarks, detects underpriced listings, sends Telegram alerts, and exposes a lightweight Chrome extension UI.

## What is included

- FastAPI backend at `apps/api`
- APScheduler worker at `apps/worker`
- Shared Python domain package at `packages/reselling_core`
- PostgreSQL schema and Alembic migration
- eBay Browse API adapter with OAuth client-credentials flow
- Deterministic rule-based matcher and median/IQR pricing engine
- Telegram alert client
- Chrome Manifest V3 extension skeleton at `apps/extension`
- pytest coverage for parser, pricing, and API health

## Local setup

1. Copy environment variables:

   ```bash
   cp .env.example .env
   ```

2. Fill in eBay credentials in `.env`:

   ```text
   EBAY_CLIENT_ID=...
   EBAY_CLIENT_SECRET=...
   EBAY_MARKETPLACE_ID=EBAY_IT
   ```

3. Start the stack:

   ```bash
   docker compose up --build
   ```

4. API should be available at:

   ```text
   http://localhost:8000/health
   ```

5. Seeded watchlist items are created by the worker on startup. You can also trigger ingestion manually:

   ```bash
   curl -X POST http://localhost:8000/ingestion/run \
     -H "Content-Type: application/json" \
     -d "{\"query\":\"PlayStation 5 console standard disc\",\"limit\":25}"
   ```

## Chrome extension

Build the extension from `apps/extension`:

```bash
npm install
npm run build
```

Load `apps/extension` as an unpacked extension in Chrome. The popup defaults to `http://localhost:8000` and asks the backend to analyze the current eBay listing page.

## Useful API endpoints

- `GET /health`
- `GET /products/families`
- `POST /ingestion/run`
- `POST /benchmarks/recompute`
- `POST /analysis/analyze-url`
- `POST /analysis/analyze-listing`
- `POST /alerts/test-telegram`

## Development commands

```bash
pip install -e ".[dev]"
pytest
ruff check .
black .
```

## Assumptions

- V1 uses active eBay Browse API listing data as the first benchmark source.
- Sold/completed comparables are deferred until a compliant API source is added.
- Pricing is deterministic and explainable; no LLM is required for the first MVP.
- Default marketplace is `EBAY_IT`, configurable with `EBAY_MARKETPLACE_ID`.

