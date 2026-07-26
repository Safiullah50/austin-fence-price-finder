from __future__ import annotations

import json
import re

from ..config import LOWES_PRODUCT_URL
from ..http_client import HttpClient
from ..models import NOT_AVAILABLE, Listing, ScrapeResult, utc_now_iso
from .base import clean, parse_money, soup


def scrape(client: HttpClient) -> ScrapeResult:
    result = ScrapeResult(source="lowes")
    text, err = client.get_text(LOWES_PRODUCT_URL)
    if err or not text:
        result.errors.append(err or "Empty Lowe's response")
        result.listings.append(
            Listing(
                store_seller="Lowe's",
                product="5/8-in x 5-1/2-in x 6-ft Cedar Dog Ear Fence Picket",
                condition=NOT_AVAILABLE,
                dimensions="5/8 in x 5-1/2 in x 6 ft",
                wood_type="Cedar",
                price_per_picket=None,
                quantity_available=NOT_AVAILABLE,
                city="Austin area",
                pickup_delivery=NOT_AVAILABLE,
                url=LOWES_PRODUCT_URL,
                date_checked=utc_now_iso(),
                inventory_confidence="not_available_online",
                notes="Could not retrieve product page HTML. Not inventing price/qty.",
                source="lowes",
                deal_category="retail",
            )
        )
        return result

    page = soup(text)
    title_el = page.select_one("h1")
    title = clean(title_el.get_text()) if title_el else (
        "5/8-in x 5-1/2-in x 6-ft Cedar Dog Ear Fence Picket"
    )
    body = page.get_text(" ", strip=True)

    price = None
    # Prefer JSON-LD
    for script in page.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or "")
        except json.JSONDecodeError:
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            offers = item.get("offers") if isinstance(item, dict) else None
            if isinstance(offers, dict) and offers.get("price") is not None:
                price = parse_money(str(offers.get("price")))
            elif isinstance(offers, list):
                for offer in offers:
                    if isinstance(offer, dict) and offer.get("price") is not None:
                        price = parse_money(str(offer.get("price")))
                        break

    if price is None:
        m = re.search(r"\$\s*([0-9]+\.[0-9]{2})", body)
        if m:
            price = parse_money(m.group(1))

    qty = NOT_AVAILABLE
    if re.search(r"back in stock|out of stock|unavailable", body, re.I):
        qty = "Out of stock / unavailable online (as shown on page text)"
        confidence = "price_listed_qty_unknown" if price is not None else "not_available_online"
    else:
        confidence = "price_listed_qty_unknown" if price is not None else "not_available_online"

    result.listings.append(
        Listing(
            store_seller="Lowe's",
            product=title,
            condition="New retail",
            dimensions="5/8 in x 5-1/2 in x 6 ft",
            wood_type="Cedar",
            price_per_picket=price,
            quantity_available=qty,
            city="Austin area (local store stock varies)",
            pickup_delivery="Store pickup / delivery via Lowe's if offered",
            url=LOWES_PRODUCT_URL,
            date_checked=utc_now_iso(),
            inventory_confidence=confidence,
            notes="Retail benchmark. Returns/cull not published as a separate online category.",
            source="lowes",
            deal_category="retail",
        )
    )
    return result