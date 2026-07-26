from __future__ import annotations

import re

from ..config import MCCOYS_IMPORT_CEDAR_URL, MCCOYS_WRC_URL
from ..http_client import HttpClient
from ..models import NOT_AVAILABLE, Listing, ScrapeResult, utc_now_iso
from .base import clean, parse_money, soup


def _parse_product(client: HttpClient, url: str, result: ScrapeResult) -> None:
    text, err = client.get_text(url)
    if err or not text:
        result.errors.append(err or f"Empty response for {url}")
        return
    page = soup(text)
    title_el = page.select_one("h1")
    title = clean(title_el.get_text()) if title_el else "McCoy's fence picket"
    body = page.get_text("\n", strip=True)

    # Restrict to the primary product block before "Similar Items" to avoid
    # sibling "CALL FOR PRICE" cards contaminating this SKU.
    primary = body
    similar_idx = re.search(r"Similar Items", body, re.I)
    if similar_idx:
        primary = body[: similar_idx.start()]

    price = None
    call_for_price = bool(re.search(r"\bCALL FOR PRICE\b", primary, re.I))
    # Prefer structured product price; ignore banner text like "orders over $50".
    # If the primary product is "CALL FOR PRICE", do not use placeholder 0.00 meta prices.
    if not call_for_price:
        meta_price = page.select_one('meta[itemprop="price"]')
        if meta_price and meta_price.get("content"):
            candidate = parse_money(meta_price["content"])
            if candidate is not None and candidate > 0:
                price = candidate
        if price is None:
            bold_prices = [
                parse_money(el.get_text())
                for el in page.select(".fw-bold")
                if "$" in el.get_text()
            ]
            bold_prices = [p for p in bold_prices if p is not None and 0.5 <= p <= 25]
            if bold_prices:
                price = bold_prices[0]

    qty = NOT_AVAILABLE
    qty_match = re.search(
        r"([0-9]{1,6})\s+Available at\s+([A-Za-z .]+)",
        primary,
        re.I,
    )
    city = "Austin South (store page); online qty may show another yard"
    if qty_match:
        qty = f"{qty_match.group(1)} available at {clean(qty_match.group(2))}"
        city = clean(qty_match.group(2))

    sku = NOT_AVAILABLE
    sku_match = re.search(r"Sku:\s*([0-9A-Za-z-]+)", primary, re.I)
    if sku_match:
        sku = sku_match.group(1)

    wood = "Import Cedar" if "import cedar" in title.lower() else (
        "Western Red Cedar" if "western red cedar" in title.lower() else "Cedar"
    )
    dims = "5/8 in x 5-1/2 in x 6 ft" if "5-1/2" in title or "5/8" in title else "6 ft dog-ear picket"

    if call_for_price and price is None:
        confidence = "not_available_online"
        notes = f"SKU {sku}: website says call for price. No invented price."
        price = None
    elif price is not None:
        confidence = (
            "confirmed_online"
            if qty_match and int(qty_match.group(1)) > 0
            else "price_listed_qty_unknown"
        )
        notes = (
            f"SKU {sku}. Online quantity is store-specific; "
            "confirm Austin South (6200 Burleson Rd)."
        )
    else:
        confidence = "not_available_online"
        notes = f"SKU {sku}: price not found on page."

    result.listings.append(
        Listing(
            store_seller="McCoy's Building Supply",
            product=title,
            condition="New retail / No. 2 (cull pile not published online)",
            dimensions=dims,
            wood_type=wood,
            price_per_picket=price,
            quantity_available=qty,
            city=city,
            pickup_delivery="In-store / lumberyard pickup",
            url=url,
            date_checked=utc_now_iso(),
            inventory_confidence=confidence,
            notes=notes,
            source="mccoys",
            deal_category="retail",
        )
    )


def scrape(client: HttpClient) -> ScrapeResult:
    result = ScrapeResult(source="mccoys")
    _parse_product(client, MCCOYS_IMPORT_CEDAR_URL, result)
    _parse_product(client, MCCOYS_WRC_URL, result)
    result.warnings.append(
        "McCoy's Austin South: 6200 Burleson Rd, 512-385-3866. "
        "Cull/discount piles are not listed online."
    )
    return result