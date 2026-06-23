"""CLI."""

from __future__ import annotations

import json
import sys

import click

from .graph import run_agent


@click.command()
@click.argument("goal")
@click.option("--url", required=True, help="Starting URL")
@click.option("--headless/--no-headless", default=True)
@click.option("--json-out", type=click.Path(), default=None, help="Write result JSON to file")
def main(goal: str, url: str, headless: bool, json_out: str | None):
    """Run a scraping goal against URL.

    Examples:

      scrape-agent "open pricing" --url https://example.com

      scrape-agent "fill email test@example.com password hunter2 submit login" --url https://site/login
    """
    result = run_agent(goal, url, headless=headless)
    payload = {
        "goal": goal,
        "url": url,
        "log": result.get("log", []),
        "extracted": result.get("extracted", []),
        "last_page": result.get("last_snapshot"),
        "error": result.get("error"),
    }
    if json_out:
        with open(json_out, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    click.echo(json.dumps(payload, indent=2))
    if result.get("error"):
        sys.exit(1)


if __name__ == "__main__":
    main()
