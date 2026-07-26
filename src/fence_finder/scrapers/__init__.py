from __future__ import annotations

from ..http_client import HttpClient
from ..models import ScrapeResult
from . import (
    craigslist,
    homedepot,
    legacy,
    local_yards,
    lowes,
    mccoys,
    public_boards,
    restore,
    viking,
)


def all_scrapers():
    return [
        ("legacy", legacy.scrape),
        ("viking", viking.scrape),
        ("mccoys", mccoys.scrape),
        ("restore", restore.scrape),
        ("lowes", lowes.scrape),
        ("homedepot", homedepot.scrape),
        ("craigslist", craigslist.scrape),
        ("local_yards", local_yards.scrape),
        ("public_boards", public_boards.scrape),
    ]


def run_all(client: HttpClient | None = None) -> list[ScrapeResult]:
    client = client or HttpClient()
    results: list[ScrapeResult] = []
    for name, fn in all_scrapers():
        try:
            results.append(fn(client))
        except Exception as exc:  # noqa: BLE001 - keep refresh resilient
            results.append(
                ScrapeResult(
                    source=name,
                    errors=[f"Unhandled scraper error in {name}: {exc}"],
                )
            )
    return results