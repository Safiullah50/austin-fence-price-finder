from __future__ import annotations

from typing import Iterable

from .config import TARGET_PRICE
from .models import NOT_AVAILABLE, Listing

BARGAIN_CATEGORIES = frozenset({"used", "surplus", "clearance"})


def sort_listings(listings: Iterable[Listing]) -> list[Listing]:
    return sorted(list(listings), key=lambda x: (x.price_sort_key(), x.store_seller, x.product))


def is_bargain_row(item: Listing) -> bool:
    """Rows most relevant when hunting under-retail / used / free deals."""
    if item.price_per_picket is not None and item.price_per_picket <= TARGET_PRICE:
        return True
    if item.deal_category in BARGAIN_CATEGORIES:
        return True
    # Prefer product/condition signals; ignore retail notes that merely mention
    # "cull/seconds not published online".
    blob = f"{item.product} {item.condition}".lower()
    if item.source in {"craigslist", "restore", "public_boards"}:
        blob = f"{blob} {item.notes}".lower()
    if any(
        w in blob
        for w in (
            "reclaimed",
            "used",
            "take down",
            "takedown",
            "leftover",
            "free",
            "surplus",
            "donated",
            "overstock",
        )
    ):
        return True
    return False


def bargain_listings(listings: Iterable[Listing]) -> list[Listing]:
    """Bargain rows first (cheapest), then other priced rows for context."""
    items = list(listings)
    bargains = sort_listings([x for x in items if is_bargain_row(x)])
    # Prefer bargains with URLs even if unpriced (e.g. Del Valle-style)
    return bargains


def summarize(listings: list[Listing]) -> dict:
    priced = sort_listings([x for x in listings if x.price_per_picket is not None])
    under = [x for x in priced if x.price_per_picket <= TARGET_PRICE]
    confirmed = [x for x in listings if x.inventory_confidence == "confirmed_online"]
    bargains = bargain_listings(listings)
    return {
        "total_rows": len(listings),
        "priced_rows": len(priced),
        "at_or_under_target": len(under),
        "bargain_rows": len(bargains),
        "target_price": TARGET_PRICE,
        "confirmed_online_inventory_rows": len(confirmed),
        "cheapest_priced": (
            {
                "store": priced[0].store_seller,
                "product": priced[0].product,
                "price": priced[0].price_per_picket,
                "url": priced[0].url,
            }
            if priced
            else None
        ),
    }


def render_table(listings: list[Listing], limit: int | None = None) -> str:
    rows = listings if limit is None else listings[:limit]
    lines = []
    header = (
        "Store/seller | Product | Condition | Dimensions | Wood type | "
        "Price per picket | Quantity available | City | Pickup/delivery | URL | Date checked | Confidence"
    )
    lines.append(header)
    lines.append("-" * len(header))
    for item in rows:
        price = (
            f"${item.price_per_picket:.2f}"
            if item.price_per_picket is not None
            else NOT_AVAILABLE
        )
        lines.append(
            " | ".join(
                [
                    item.store_seller,
                    item.product.replace("\n", " ")[:80],
                    (item.condition or NOT_AVAILABLE)[:40],
                    (item.dimensions or NOT_AVAILABLE)[:30],
                    (item.wood_type or NOT_AVAILABLE)[:20],
                    price,
                    (item.quantity_available or NOT_AVAILABLE)[:40],
                    (item.city or NOT_AVAILABLE)[:28],
                    (item.pickup_delivery or NOT_AVAILABLE)[:28],
                    item.url[:60],
                    item.date_checked,
                    item.inventory_confidence,
                ]
            )
        )
    return "\n".join(lines)