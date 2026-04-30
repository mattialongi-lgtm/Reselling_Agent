import type { PageListingContext } from "../shared/types";

function parsePrice(raw: string | null): { price?: string; currency?: string } {
  if (!raw) return {};
  const text = raw.replace(/\s+/g, " ").trim();
  const currency = text.includes("$") ? "USD" : text.includes("£") ? "GBP" : "EUR";
  const match = text.match(/([0-9]+(?:[.,][0-9]{1,2})?)/);
  return match ? { price: match[1].replace(",", "."), currency } : { currency };
}

function extractListingContext(): PageListingContext {
  const title =
    document.querySelector<HTMLElement>("#itemTitle")?.innerText.replace("Details about", "").trim() ||
    document.querySelector<HTMLElement>("[data-testid='x-item-title']")?.innerText.trim() ||
    document.querySelector<HTMLElement>("h1")?.innerText.trim();
  const priceText =
    document.querySelector<HTMLElement>("[itemprop='price']")?.getAttribute("content") ||
    document.querySelector<HTMLElement>(".x-price-primary")?.innerText ||
    document.querySelector<HTMLElement>("#prcIsum")?.innerText ||
    document.querySelector<HTMLElement>("#mm-saleDscPrc")?.innerText;
  const parsedPrice = parsePrice(priceText);
  return {
    url: window.location.href,
    title,
    price: parsedPrice.price,
    currency: parsedPrice.currency
  };
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type === "GET_LISTING_CONTEXT") {
    sendResponse(extractListingContext());
  }
  return true;
});

