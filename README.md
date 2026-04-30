# chargeback-drafter

Drafts chargeback dispute responses for Stripe/Square/Adyen merchants.
Reads order + claim + support history; outputs a ready-to-paste rebuttal
letter, evidence checklist, and an honest win-probability estimate.

## Pricing

- $99/dispute — pay-per-use
- $499/mo — unlimited disputes for a single merchant
- $1,499/mo — agency tier; up to 25 merchants
- 25% rev-share on recovered chargeback funds (alternative)

The cost edge: Claude Sonnet at ~$0.30/dispute. We charge $99. Massive
margin even before factoring the 60-90% rep-saved-by-recovery value
to the merchant.

## Why merchants pay

- Average chargeback lost = $50-500 in disputed amount + $15-100 fee
  + lost product/service.
- Win rate on un-disputed: 0%. Win rate on naively-disputed: 15-20%.
- Win rate with a well-structured letter that hits the issuer's
  fact-checking checklist: 50-75%.
- A merchant with 50 chargebacks/mo at $80 average × 50% lift in win
  rate = $2,000/mo recovered. Pays $499/mo subscription with
  margin to spare.

## Pipeline

```
Stripe webhook → dispute.created
     │
     ▼
Pull order details from Stripe API
     │
     ▼
Pull support history from help-desk API
     │
     ▼
draft.py — Claude Sonnet → rebuttal letter + evidence checklist
     │
     ▼
Email merchant for approval → upload to Stripe dashboard
```

## Run

```powershell
cd C:\openclaw-products\chargeback-drafter
python -m venv .venv
.\.venv\Scripts\activate
pip install -e .
$env:ANTHROPIC_API_KEY="sk-ant-..."

chargeback draft \
  --reason product_not_received \
  --order-json ./order-1042.json \
  --claim "Customer says they never received the package" \
  --out ./drafts/1042.md
```

## Roadmap

- [ ] Stripe webhook listener (auto-draft on dispute.created)
- [ ] Stripe Files API integration (auto-attach evidence PDFs)
- [ ] Square + Adyen support
- [ ] Help-desk integrations (Gorgias, Help Scout)
- [ ] Win/loss tracker → calibrate win-prob estimates over time
- [ ] Bulk-mode for high-volume merchants
