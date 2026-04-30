from __future__ import annotations

import base64
from datetime import datetime
from decimal import Decimal
from typing import Any

import httpx

from reselling_core.config import get_settings
from reselling_core.domain.schemas import NormalizedListing, SellerInfo
from reselling_core.matching import RuleBasedMatcher


class EbayBrowseAdapter:
    """Official eBay Browse API adapter for active listing ingestion."""

    marketplace = "EBAY"

    def __init__(self):
        self.settings = get_settings()
        self._access_token: str | None = None
        self._matcher = RuleBasedMatcher()

    async def search(self, query: str, limit: int = 50, offset: int = 0) -> list[NormalizedListing]:
        token = await self._get_access_token()
        params = {"q": query, "limit": str(limit), "offset": str(offset), "sort": "newlyListed"}
        headers = {
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": self.settings.ebay_marketplace_id,
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self.settings.ebay_base_url}/buy/browse/v1/item_summary/search",
                params=params,
                headers=headers,
            )
            response.raise_for_status()
            payload = response.json()
        return [self._normalize_item(item) for item in payload.get("itemSummaries", [])]

    async def _get_access_token(self) -> str:
        if self._access_token:
            return self._access_token
        if not self.settings.ebay_client_id or not self.settings.ebay_client_secret:
            raise RuntimeError("eBay credentials are missing. Set EBAY_CLIENT_ID and EBAY_CLIENT_SECRET.")

        credentials = f"{self.settings.ebay_client_id}:{self.settings.ebay_client_secret}".encode()
        auth = base64.b64encode(credentials).decode()
        data = {"grant_type": "client_credentials", "scope": self.settings.ebay_oauth_scope}
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                f"{self.settings.ebay_base_url}/identity/v1/oauth2/token",
                headers={"Content-Type": "application/x-www-form-urlencoded", "Authorization": f"Basic {auth}"},
                data=data,
            )
            response.raise_for_status()
            payload = response.json()
        self._access_token = payload["access_token"]
        return self._access_token

    def _normalize_item(self, item: dict[str, Any]) -> NormalizedListing:
        title = item.get("title") or "Untitled eBay listing"
        condition = item.get("condition")
        match = self._matcher.match(title=title, condition=condition)
        price = _money(item.get("price", {}).get("value"))
        shipping = _shipping_cost(item)
        seller = item.get("seller") or {}
        image_urls = [item.get("image", {}).get("imageUrl")] if item.get("image") else []
        image_urls.extend(image.get("imageUrl") for image in item.get("additionalImages", []) if image.get("imageUrl"))

        return NormalizedListing(
            marketplace=self.marketplace,
            external_listing_id=item.get("itemId") or item.get("legacyItemId") or item.get("itemHref", ""),
            url=item.get("itemWebUrl") or item.get("itemAffiliateWebUrl") or "",
            title=title,
            description=None,
            product_family=match.product_family,
            variant=match.variant,
            condition=condition,
            condition_band=match.condition_band,
            is_bundle=match.is_bundle,
            bundle_flags=match.bundle_flags,
            included_accessories=match.included_accessories,
            price=price,
            shipping_cost=shipping,
            currency=item.get("price", {}).get("currency") or "EUR",
            seller=SellerInfo(
                username=seller.get("username"),
                feedback_score=seller.get("feedbackScore"),
                feedback_percentage=seller.get("feedbackPercentage"),
            ),
            listing_started_at=_parse_datetime(item.get("itemCreationDate") or item.get("itemOriginDate")),
            image_urls=[url for url in image_urls if url],
            raw=item,
        )


def _shipping_cost(item: dict[str, Any]) -> Decimal:
    for option in item.get("shippingOptions", []):
        cost = option.get("shippingCost")
        if cost and cost.get("value") is not None:
            return _money(cost.get("value"))
    return Decimal("0.00")


def _money(value: Any) -> Decimal:
    if value is None or value == "":
        return Decimal("0.00")
    return Decimal(str(value)).quantize(Decimal("0.01"))


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

