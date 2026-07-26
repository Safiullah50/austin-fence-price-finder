from __future__ import annotations

import html
import re
from typing import Iterable, Optional

from bs4 import BeautifulSoup

from ..models import NOT_AVAILABLE, Listing, utc_now_iso


def soup(text: str) -> BeautifulSoup:
    return BeautifulSoup(text, "lxml")


def clean(text: Optional[str]) -> str:
    if not text:
        return ""
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def looks_like_6ft_picket(name: str) -> bool:
    n = name.lower()
    if "rail" in n or "post" in n or "panel" in n and "picket" not in n:
        return False
    has_6 = bool(re.search(r"\b6['′]|6\s*ft|6'|x6'|x6\b|6-ft|6 ft", n))
    has_picket_or_fence = "picket" in n or "fence" in n or "dog" in n
    return has_6 and has_picket_or_fence


def preferred_width(name: str) -> bool:
    n = name.lower()
    # Prefer ~5.5-6" / 1x6; still keep 1x4 as secondary if clearly a picket
    if re.search(r"5\.5|5-1/2|5 1/2|1\s*x\s*6|1\"\s*x\s*6|x5\.5|5/8x5", n):
        return True
    if "1x4" in n or "x3.5" in n or '1" x 4' in n:
        return False
    return True


def parse_money(text: str) -> Optional[float]:
    m = re.search(r"\$?\s*([0-9]+(?:\.[0-9]{1,2})?)", text.replace(",", ""))
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def stub_unavailable(
    *,
    store_seller: str,
    product: str,
    city: str,
    url: str,
    source: str,
    notes: str,
    inventory_confidence: str = "not_available_online",
    wood_type: str = NOT_AVAILABLE,
    dimensions: str = NOT_AVAILABLE,
    condition: str = NOT_AVAILABLE,
    pickup_delivery: str = NOT_AVAILABLE,
    deal_category: str = "unknown",
) -> Listing:
    return Listing(
        store_seller=store_seller,
        product=product,
        condition=condition,
        dimensions=dimensions,
        wood_type=wood_type,
        price_per_picket=None,
        quantity_available=NOT_AVAILABLE,
        city=city,
        pickup_delivery=pickup_delivery,
        url=url,
        date_checked=utc_now_iso(),
        inventory_confidence=inventory_confidence,
        notes=notes,
        source=source,
        deal_category=deal_category,
    )


def filter_relevant(listings: Iterable[Listing]) -> list[Listing]:
    out = []
    for listing in listings:
        name = f"{listing.product} {listing.dimensions} {listing.notes}".lower()
        if looks_like_6ft_picket(name) or "1x6" in name or "5.5x6" in name or "5-1/2" in name:
            out.append(listing)
        elif listing.price_per_picket is None and "no priced" in listing.notes.lower():
            out.append(listing)
    return out