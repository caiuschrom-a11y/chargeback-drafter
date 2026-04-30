"""chargeback-drafter CLI."""

from __future__ import annotations

import json
from pathlib import Path

import click

from .draft import draft_dispute


@click.group()
def cli() -> None:
    """Draft chargeback dispute responses."""


@cli.command()
@click.option("--reason", required=True, help="Reason code (e.g. fraudulent, product_not_received)")
@click.option("--order-json", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--claim", help="Customer claim narrative")
@click.option("--support", help="Path to support history text")
@click.option("--out", type=click.Path(path_type=Path))
def draft(reason: str, order_json: Path, claim: str | None, support: str | None, out: Path | None) -> None:
    """Draft a single dispute response."""
    order = json.loads(order_json.read_text(encoding="utf-8"))
    support_text = Path(support).read_text(encoding="utf-8") if support else ""
    d = draft_dispute(reason_code=reason, order=order, customer_claim=claim or "", support_history=support_text)

    output = (
        f"# Dispute draft — win probability: {d.win_probability:.0%}\n\n"
        f"_{d.reasoning}_\n\n"
        f"## Rebuttal letter\n\n{d.rebuttal_letter}\n\n"
        f"## Evidence checklist\n"
        + "\n".join(f"- [ ] {item}" for item in d.evidence_checklist)
    )
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(output, encoding="utf-8")
        click.echo(f"wrote {out}")
    else:
        click.echo(output)


if __name__ == "__main__":
    cli()
