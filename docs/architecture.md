# Architecture

The MVP is split into API, worker, shared core package, PostgreSQL, and Chrome extension.

The backend exposes analysis, ingestion, benchmark, listing, watchlist, product, and alert endpoints. It keeps framework glue in route modules and delegates business behavior to `reselling_core`.

The worker runs APScheduler jobs for ingestion, benchmark recomputation, and alert detection. Celery is intentionally deferred until the system needs durable queues, parallel workers, or retry orchestration.

The marketplace layer starts with `EbayBrowseAdapter`, which uses the official eBay Browse API and normalizes external responses into `NormalizedListing`.

The pricing pipeline is:

1. Ingest active marketplace listings.
2. Normalize title, price, shipping, condition, seller, images, and raw payload.
3. Match product family, variant, condition band, accessories, and bundle risk.
4. Store snapshots and comparable cluster membership.
5. Compute median/IQR benchmarks by family, variant, condition band, and currency.
6. Detect deals using discount, comparable count, confidence, and expected margin thresholds.
7. Send alerts through configured channels.

