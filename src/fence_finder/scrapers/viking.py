from __future__ import annotations

import re

from ..config import VIKING_6FT_URL, VIKING_PROMO_URL
from ..http_client import HttpClient
from ..models import NOT_AVAILABLE, Listing, ScrapeResult, utc_now_iso
from .base import parse_money, soup


def scrape(client: HttpClient) -> ScrapeResult:
    result = ScrapeResult(source="viking")
    text, err = client.get_text(VIKING_PROMO_URL)
    if err or not text:
        result.errors.append(err or "Empty response from Viking promo page")
        # Still try 6ft page for presence
    else:
        page_text = soup(text).get_text(" ", strip=True)
        outdated = "outdated promotions" in page_text.lower() or "may no longer be valid" in page_text.lower()

        # Retail Price $3.58 (1" x 6" x 6' #3)
        retail = re.search(
            r"Retail Price\s*\$?\s*([0-9]+(?:\.[0-9]+)?)\s*\(\s*1\s*[\"″]?\s*x\s*6\s*[\"″]?\s*x\s*6",
            page_text,
            re.I,
        )
        contractor = re.search(
            r"Contractor Price\s*\$?\s*([0-9]+(?:\.[0-9]+)?)\s*\(\s*1\s*[\"″]?\s*x\s*6\s*[\"″]?\s*x\s*6",
            page_text,
            re.I,
        )

        common = dict(
            store_seller="Viking Fence",
            product='1" x 6" x 6\' #3 cedar (flat-top or dog ear)',
            condition="Promo grade #3 (seconds/rejects not separately listed)",
            dimensions='1" x 6" x 6\'',
            wood_type="Cedar",
            quantity_available=NOT_AVAILABLE,
            pickup_delivery="Material yard pickup",
            url=VIKING_PROMO_URL,
            date_checked=utc_now_iso(),
            inventory_confidence="price_listed_qty_unknown",
            source="viking",
        )
        note_base = (
            "Price published on Viking promo page. Inventory subject to prior sales. "
            "Quantity not published online."
        )
        if outdated:
            note_base += " Site warns website pricing may reflect outdated promotions."

        if retail:
            result.listings.append(
                Listing(
                    **common,
                    price_per_picket=parse_money(retail.group(1)),
                    city="Austin (North Material Sales / SE Mustang Ridge)",
                    notes=note_base + " Retail price.",
                    deal_category="retail",
                )
            )
        if contractor:
            result.listings.append(
                Listing(
                    **common,
                    price_per_picket=parse_money(contractor.group(1)),
                    city="Austin (North Material Sales / SE Mustang Ridge)",
                    notes=note_base + " Contractor price (inquire).",
                    deal_category="clearance",
                )
            )

        # Also capture published 1x4x6 promo if present (cheaper but narrower)
        for label, regex in [
            ("1x4x6 #3", r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*\(\s*1\s*[\"″]?\s*x\s*4\s*[\"″]?\s*x\s*6\s*['′]?\s*#3"),
        ]:
            m = re.search(regex, page_text, re.I)
            if m:
                result.listings.append(
                    Listing(
                        store_seller="Viking Fence",
                        product=f'1" x 4" x 6\' #3 cedar (flat-top or dog ear) — narrower than target',
                        condition="Promo grade #3",
                        dimensions='1" x 4" x 6\'',
                        wood_type="Cedar",
                        price_per_picket=parse_money(m.group(1)),
                        quantity_available=NOT_AVAILABLE,
                        city="Austin (North Material Sales / SE Mustang Ridge)",
                        pickup_delivery="Material yard pickup",
                        url=VIKING_PROMO_URL,
                        date_checked=utc_now_iso(),
                        inventory_confidence="price_listed_qty_unknown",
                        notes=note_base + " Narrower than preferred 5.5–6 in width.",
                        source="viking",
                        deal_category="retail",
                    )
                )

    text6, err6 = client.get_text(VIKING_6FT_URL)
    if err6 or not text6:
        result.warnings.append(err6 or "Could not load Viking 6-ft page")
    else:
        if not result.listings:
            result.listings.append(
                Listing(
                    store_seller="Viking Fence",
                    product="6 foot cedar fence pickets (dog ear / flat top / gothic)",
                    condition=NOT_AVAILABLE,
                    dimensions="6 ft (thickness advertised ~3/4 in)",
                    wood_type="Western Red Cedar",
                    price_per_picket=None,
                    quantity_available=NOT_AVAILABLE,
                    city="Austin / Mustang Ridge",
                    pickup_delivery="Material yard pickup",
                    url=VIKING_6FT_URL,
                    date_checked=utc_now_iso(),
                    inventory_confidence="not_available_online",
                    notes="6-ft product page found; no numeric picket price published on that page.",
                    source="viking",
                    deal_category="retail",
                )
            )
        result.warnings.append(
            "Viking does not publish seconds/damaged-bundle inventory online; call yards for that."
        )

    # Location reference rows are not separate priced listings
    result.warnings.append(
        "Yards: North Austin 9602 Gray Blvd (737-313-0394); "
        "SE 11701 Von Quintus Rd Mustang Ridge (512-777-2900)."
    )
    return result