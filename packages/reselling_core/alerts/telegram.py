from __future__ import annotations

import httpx

from reselling_core.config import get_settings
from reselling_core.domain.schemas import DealAnalysis


class TelegramAlertClient:
    def __init__(self, bot_token: str | None = None, chat_id: str | None = None):
        settings = get_settings()
        self.bot_token = bot_token or settings.telegram_bot_token
        self.chat_id = chat_id or settings.telegram_chat_id

    @property
    def configured(self) -> bool:
        return bool(self.bot_token and self.chat_id)

    async def send_message(self, text: str) -> dict:
        if not self.configured:
            raise RuntimeError("Telegram is not configured. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID.")
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(url, json={"chat_id": self.chat_id, "text": text, "disable_web_page_preview": False})
            response.raise_for_status()
            return response.json()

    async def send_deal(self, analysis: DealAnalysis) -> dict:
        return await self.send_message(format_deal_message(analysis))


def format_deal_message(analysis: DealAnalysis) -> str:
    listing = analysis.listing
    benchmark = analysis.benchmark
    decision = analysis.decision
    lines = [
        "Deal candidate detected",
        f"{listing.title}",
        f"Marketplace: {listing.marketplace}",
        f"Price: {listing.price} {listing.currency}",
        f"Shipping: {listing.shipping_cost} {listing.currency}",
        f"Total cost: {listing.total_acquisition_cost} {listing.currency}",
    ]
    if benchmark:
        lines.extend(
            [
                f"Fair value: {benchmark.fair_value} {benchmark.currency}",
                f"Range: {benchmark.low_expected} - {benchmark.high_expected}",
                f"Comparables: {benchmark.comparable_count}",
            ]
        )
    if decision:
        lines.extend(
            [
                f"Discount: {decision.discount_percent:.2%}",
                f"Expected margin: {decision.expected_margin} {listing.currency}",
                f"Confidence: {decision.confidence_score:.2f}",
                "Why: " + "; ".join(decision.reasons),
            ]
        )
    lines.append(str(listing.url))
    return "\n".join(lines)
