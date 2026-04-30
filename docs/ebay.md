# eBay Integration

V1 uses the official eBay Browse API.

Relevant endpoints:

- OAuth token: `POST /identity/v1/oauth2/token`
- Search listings: `GET /buy/browse/v1/item_summary/search`

Required environment:

```text
EBAY_CLIENT_ID=
EBAY_CLIENT_SECRET=
EBAY_MARKETPLACE_ID=EBAY_IT
EBAY_BASE_URL=https://api.ebay.com
EBAY_OAUTH_SCOPE=https://api.ebay.com/oauth/api_scope
```

The adapter sends `X-EBAY-C-MARKETPLACE-ID` and uses `sort=newlyListed` for ingestion. It does not scrape pages or rely on fragile HTML.

The first MVP normalizes item summaries only. Detailed item calls, sold-listing sources, and Marketplace Insights/Terapeak integrations are future additions.

