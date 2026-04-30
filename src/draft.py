"""Draft a chargeback dispute response.

Inputs:
  - Reason code (e.g. "fraudulent", "subscription_canceled", "product_not_received")
  - Order details (date, items, amount, shipping address, tracking)
  - Communication history (any customer support tickets / emails)
  - Customer claim (the chargeback narrative the issuer received)

Output:
  - Rebuttal letter (markdown, ready to upload to Stripe dashboard)
  - Evidence checklist (which docs to attach)
  - Win-probability estimate
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

MODEL = "claude-sonnet-4-6"   # quality matters here


@dataclass
class DisputeDraft:
    rebuttal_letter: str
    evidence_checklist: list[str]
    win_probability: float
    reasoning: str


SYSTEM_PROMPT = """You are an experienced chargeback-dispute specialist. You draft the merchant's rebuttal.

Output STRICT JSON:
{
  "rebuttal_letter": "the full letter, ready to copy into Stripe dashboard. Markdown OK.",
  "evidence_checklist": ["..."],   // docs the merchant should attach
  "win_probability": 0.0-1.0,
  "reasoning": "<= 100 words explaining the win-probability estimate"
}

Rules for the letter:
- Lead with the SPECIFIC facts, not boilerplate.
- Cite dates, amounts, IP/device/email evidence when present.
- For "product_not_received": center on tracking + delivery proof.
- For "fraudulent": center on AVS/CVV match, prior order history, shipping = billing.
- For "subscription_canceled": cite the explicit cancellation date in the customer
  account. If they DIDN'T cancel, say so plainly.
- Tone: factual, professional, never aggressive.
- 200-500 words.

Win-probability heuristics:
- "fraudulent" w/ AVS+CVV match + same shipping/billing: 0.7-0.9
- "fraudulent" w/ delivery confirmation + return prior history: 0.6-0.8
- "product_not_received" w/ tracking delivered: 0.8-0.95
- "product_not_received" w/o tracking: 0.1-0.3
- "subscription_canceled" if customer never canceled in app: 0.5-0.7
- "duplicate_charge" if not actually duplicate: 0.7-0.9
- Default: 0.4-0.6 — be honest with the merchant.
"""


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def draft_dispute(*, reason_code: str, order: dict, customer_claim: str = "",
                   support_history: str = "", api_key: str | None = None) -> DisputeDraft:
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")
    client = anthropic.Anthropic(api_key=api_key)

    user = f"""## Reason code
{reason_code}

## Order
{json.dumps(order, indent=2, default=str)}

## Customer claim
{customer_claim or '(not provided)'}

## Prior support history
{support_history or '(none)'}
"""

    resp = client.messages.create(
        model=MODEL, max_tokens=2500,
        system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user}],
    )
    text = resp.content[0].text.strip()
    if text.startswith("```"):
        text = text.strip("`").lstrip("json").strip()
    data = json.loads(text)
    return DisputeDraft(
        rebuttal_letter=str(data.get("rebuttal_letter", "")),
        evidence_checklist=list(data.get("evidence_checklist", []) or []),
        win_probability=float(data.get("win_probability", 0.0)),
        reasoning=str(data.get("reasoning", ""))[:500],
    )
