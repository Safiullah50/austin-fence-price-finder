from __future__ import annotations

import json
import re

from ..config import HD_PRODUCT_URL
from ..http_client import HttpClient
from ..models import NOT_AVAILABLE, Listing, ScrapeResult, utc_now_iso
from .base import clean, parse_money, soup


def scrape(client: HttpClient) -> ScrapeResult:
    result = ScrapeResult(source="homedepot")
    text, err = client.get_text(HD_PRODUCT_URL)
    if err or not text:
        result.errors.append(err or "Empty Home Depot response")
        result.listings.append(
            Listing(
                store_seller="Home Depot",
                product="3/4 in. x 5-1/2 in. x 6 ft. Cedar Dog-Ear Kiln-Dried Fence Picket",
                condition=NOT_AVAILABLE,
                dimensions="3/4 in x 5-1/2 in x 6 ft",
                wood_type="Cedar",
                price_per_picket=None,
                quantity_available=NOT_AVAILABLE,
                city="Austin area",
                pickup_delivery=NOT_AVAILABLE,
                url=HD_PRODUCT_URL,
                date_checked=utc_now_iso(),
                inventory_confidence="not_available_online",
                notes="Could not retrieve product page HTML. Not inventing price/qty.",
                source="homedepot",
                deal_category="retail",
            )
        )
        return result

    page = soup(text)
    title_el = page.select_one("h1")
    title = clean(title_el.get_text()) if title_el else (
        "3/4 in. x 5-1/2 in. x 6 ft. Cedar Dog-Ear Kiln-Dried Fence Picket"
    )
    body = page.get_text(" ", strip=True)

    price = None
    for script in page.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or "")
        except json.JSONDecodeError:
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if not isinstance(item, dict):
                continue
            offers = item.get("offers")
            if isinstance(offers, dict) and offers.get("price") is not None:
                price = parse_money(str(offers.get("price")))
            elif isinstance(offers, list):
                for offer in offers:
                    if isinstance(offer, dict) and offer.get("price") is not None:
                        price = parse_money(str(offer.get("price")))
                        break

    if price is None:
        # Home Depot often embeds price in JSON blobs
        m = re.search(r'"value"\s*:\s*([0-9]+\.[0-9]{2})', text)
        if m:
            price = parse_money(m.group(1))
        else:
            m = re.search(r"\$\s*([0-9]+\.[0-9]{2})", body)
            if m:
                price = parse_money(m.group(1))

    qty = NOT_AVAILABLE
    confidence = "price_listed_qty_unknown" if price is not None else "not_available_online"

    result.listings.append(
        Listing(
            store_seller="Home Depot",
            product=title,
            condition="New retail",
            dimensions="3/4 in x 5-1/2 in x 6 ft",
            wood_type="Cedar",
            price_per_picket=price,
            quantity_available=qty,
            city="Austin area (local store stock varies)",
            pickup_delivery="Store pickup / delivery via Home Depot if offered",
            url=HD_PRODUCT_URL,
            date_checked=utc_now_iso(),
            inventory_confidence=confidence,
            notes="Retail listing. Clearance/cull not guaranteed on this product URL.",
            source="homedepot",
            deal_category="retail",
        )
    )
    return result