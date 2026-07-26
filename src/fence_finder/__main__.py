from __future__ import annotations

import argparse
import json
import sys

from .config import LATEST_JSON, TARGET_PRICE
from .http_client import HttpClient
from .models import Listing, utc_now_iso
from .report import bargain_listings, render_table, sort_listings, summarize
from .scrapers import run_all
from .storage import save_run


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="fence_finder",
        description=(
            "Find published Austin-area prices for ~6-ft wood fence pickets. "
            "Does not invent inventory, contact sellers, or bypass site protections."
        ),
    )
    p.add_argument(
        "command",
        nargs="?",
        default="refresh",
        choices=["refresh", "show", "summary"],
        help="refresh = scrape+save; show = print latest table; summary = counts only",
    )
    p.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Max rows to print to the terminal (all rows still saved)",
    )
    p.add_argument(
        "--include-search-hits",
        action="store_true",
        help="Include unverified web-search hits (default: hide those from terminal table)",
    )
    p.add_argument(
        "--bargains",
        action="store_true",
        help=(
            "Focus terminal output on used/surplus/clearance/under-target rows "
            "(full dataset still saved)"
        ),
    )
    return p


def _load_latest() -> list[Listing]:
    if not LATEST_JSON.exists():
        raise FileNotFoundError("No latest.json yet. Run: ./run.sh refresh")
    payload = json.loads(LATEST_JSON.read_text(encoding="utf-8"))
    return [Listing(**row) for row in payload.get("listings", [])]


def _filter_display(
    listings: list[Listing], *, include_search_hits: bool, bargains: bool
) -> list[Listing]:
    display = listings
    if not include_search_hits:
        display = [
            x
            for x in display
            if not (
                x.source == "public_boards"
                and x.store_seller.startswith("Web search result")
            )
        ]
    if bargains:
        display = bargain_listings(display)
    return display


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command in {"show", "summary"}:
        try:
            listings = sort_listings(_load_latest())
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        if args.command == "summary":
            print(summarize(listings))
            return 0
        display = _filter_display(
            listings,
            include_search_hits=args.include_search_hits,
            bargains=args.bargains,
        )
        if args.bargains:
            print(f"Bargain view ({len(display)} of {len(listings)} saved rows)\n")
        print(render_table(display, limit=args.limit))
        return 0

    # refresh
    client = HttpClient()
    results = run_all(client)
    listings: list[Listing] = []
    errors: list[str] = []
    warnings: list[str] = []
    for result in results:
        listings.extend(result.listings)
        errors.extend(result.errors)
        warnings.extend(result.warnings)

    listings = sort_listings(listings)
    meta = {
        "ran_at": utc_now_iso(),
        "target_price": TARGET_PRICE,
        "summary": summarize(listings),
        "errors": errors,
        "warnings": warnings,
        "sources": [r.source for r in results],
        "rules": [
            "Do not invent prices, inventory, URLs, or availability",
            "If unpublished online, show Not available online",
            "Do not contact sellers / submit forms / bypass CAPTCHAs",
            "Distinguish confirmed online inventory from in-store-only unconfirmed",
        ],
    }
    paths = save_run(listings, meta)

    display = _filter_display(
        listings,
        include_search_hits=args.include_search_hits,
        bargains=args.bargains,
    )

    print(f"Target price: ${TARGET_PRICE:.2f} per picket")
    print(f"Saved {len(listings)} rows")
    for key, path in paths.items():
        print(f"  {key}: {path}")
    print()
    print(summarize(listings))
    print()
    under = [
        x
        for x in listings
        if x.price_per_picket is not None and x.price_per_picket <= TARGET_PRICE
    ]
    if not under:
        print(
            f"No published per-picket prices at or under ${TARGET_PRICE:.2f} were found. "
            + (
                "Showing bargain/used/surplus rows."
                if args.bargains
                else "Showing cheapest published options instead."
            )
        )
    else:
        print(f"Found {len(under)} published per-picket price(s) <= ${TARGET_PRICE:.2f}.")
    if args.bargains:
        print(f"Bargain view: {len(display)} row(s) (full save still has {len(listings)}).")
    print()
    print(render_table(display, limit=args.limit))
    print(
        "\nCall-only / manual gaps also saved in Excel sheet "
        "'Call-Only Manual Gaps' (Facebook/Nextdoor/ReStore cull, etc.)."
    )

    if errors:
        print("\nErrors:")
        for e in errors:
            print(f"  - {e}")
    if warnings:
        print("\nWarnings / notes:")
        for w in warnings[:40]:
            print(f"  - {w}")
        if len(warnings) > 40:
            print(f"  ... {len(warnings) - 40} more")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())