from __future__ import annotations

import re

from ..config import LEGACY_PICKETS_URL
from ..http_client import HttpClient
from ..models import NOT_AVAILABLE, Listing, ScrapeResult, utc_now_iso
from .base import clean, parse_money, preferred_width, soup


def scrape(client: HttpClient) -> ScrapeResult:
    result = ScrapeResult(source="legacy")
    text, err = client.get_text(LEGACY_PICKETS_URL)
    if err or not text:
        result.errors.append(err or "Empty response")
        return result

    page = soup(text)
    # Product titles appear as h6/a text in Odoo catalog
    cards = page.select(".oe_product, .o_wsale_product_btn, form[action='/shop/cart/update']")
    seen = set()

    # Fallback: walk all links that look like pickets and nearby prices in text dump
    body_text = page.get_text("\n", strip=True)
    body_text = body_text.replace("&#39;", "'")

    # Pattern like: 5/8x5.5x6' DE KD Cedar Fence Picket\n$\n2.75
    pattern = re.compile(
        r"(?P<name>(?:3/4|5/8|1x4|1x6)[^\n]{0,90}(?:Picket|picket|Cedar)[^\n]{0,40})"
        r"\s*\$\s*(?P<price>[0-9]+(?:\.[0-9]+)?)",
        re.I,
    )
    # Prefer true pickets; allow 1x4x8 cedar trim only if labeled picket/fence
    for match in pattern.finditer(body_text):
        name = clean(match.group("name"))
        price = parse_money(match.group("price"))
        if not name or price is None:
            continue
        lower = name.lower()
        if "panel" in lower and "picket" not in lower:
            continue
        if "picket" not in lower and "dog" not in lower:
            continue
        key = (name.lower(), price)
        if key in seen:
            continue
        seen.add(key)

        wood = "Cedar" if "cedar" in name.lower() else (
            "Pressure-treated pine" if "syp" in name.lower() or "pressure treated" in name.lower() else NOT_AVAILABLE
        )
        dims = NOT_AVAILABLE
        dm = re.search(
            r"([0-9]+(?:/[0-9]+)?x[0-9.]+x[0-9]+['’′]?)",
            name,
            re.I,
        )
        if dm:
            dims = dm.group(1)

        confidence = "price_listed_qty_unknown"
        notes = "Listed on Legacy Austin standard price list. Quantity not published online; in-store pickup."
        if not preferred_width(name):
            notes += " Narrower than preferred 5.5–6 in width."

        result.listings.append(
            Listing(
                store_seller="Legacy Builder Supply Austin",
                product=name,
                condition="New (retail list; seconds/cull not published online)",
                dimensions=dims,
                wood_type=wood,
                price_per_picket=price,
                quantity_available=NOT_AVAILABLE,
                city="Pflugerville",
                pickup_delivery="In-store pickup",
                url=LEGACY_PICKETS_URL,
                date_checked=utc_now_iso(),
                inventory_confidence=confidence,
                notes=notes,
                source="legacy",
                deal_category="retail",
            )
        )

    if not result.listings:
        result.warnings.append(
            "Legacy page loaded but no picket prices could be parsed. Not inventing listings."
        )
    # Explicit note: returns/cull not on site
    if cards is not None:
        result.warnings.append(
            "No customer-returns/cull/seconds inventory published on Legacy website."
        )
    return result