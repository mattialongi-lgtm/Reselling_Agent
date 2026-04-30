import type { DealAnalysis, PageListingContext } from "../shared/types";

const backendUrlInput = document.querySelector<HTMLInputElement>("#backendUrl")!;
const analyzeButton = document.querySelector<HTMLButtonElement>("#analyze")!;
const statusEl = document.querySelector<HTMLElement>("#status")!;
const resultEl = document.querySelector<HTMLElement>("#result")!;

chrome.storage.sync.get(["backendUrl"], (stored) => {
  if (stored.backendUrl) backendUrlInput.value = stored.backendUrl;
});

backendUrlInput.addEventListener("change", () => {
  chrome.storage.sync.set({ backendUrl: backendUrlInput.value });
});

analyzeButton.addEventListener("click", async () => {
  try {
    setStatus("Reading page");
    resultEl.hidden = true;
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab.id) {
      setStatus("No active tab");
      return;
    }
    const context = await chrome.tabs.sendMessage<PageListingContext>(tab.id, { type: "GET_LISTING_CONTEXT" });
    setStatus("Analyzing");
    const response = await fetch(`${backendUrlInput.value.replace(/\/$/, "")}/analysis/analyze-url`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        url: context.url,
        title: context.title,
        price: context.price,
        currency: context.currency || "EUR"
      })
    });
    if (!response.ok) {
      setStatus(`API error ${response.status}`);
      return;
    }
    const analysis = (await response.json()) as DealAnalysis;
    renderAnalysis(analysis);
    setStatus("Done");
  } catch (error) {
    setStatus(error instanceof Error ? error.message : "Analysis failed");
  }
});

function renderAnalysis(analysis: DealAnalysis): void {
  const decisionText = analysis.decision?.is_deal ? "Deal candidate" : "Not a deal yet";
  const benchmark = analysis.benchmark
    ? `<dl><dt>Fair value</dt><dd>${analysis.benchmark.fair_value}</dd><dt>Comparables</dt><dd>${analysis.benchmark.comparable_count}</dd></dl>`
    : "<p>No benchmark available yet.</p>";
  const reasons = [...analysis.match.reasons, ...(analysis.decision?.reasons || [])]
    .slice(0, 5)
    .map((reason) => `<li>${escapeHtml(reason)}</li>`)
    .join("");
  resultEl.innerHTML = `
    <div class="score">${analysis.score}</div>
    <h2>${decisionText}</h2>
    <p>${escapeHtml(analysis.match.product_family || "Unknown product")} · ${escapeHtml(analysis.match.condition_band)}</p>
    ${benchmark}
    <ul>${reasons}</ul>
  `;
  resultEl.hidden = false;
}

function setStatus(value: string): void {
  statusEl.textContent = value;
}

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (char) => {
    const entities: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
    return entities[char];
  });
}
