from __future__ import annotations

import re
from urllib.parse import quote_plus, urljoin

from ..http_client import HttpClient
from ..models import NOT_AVAILABLE, Listing, ScrapeResult, utc_now_iso
from .base import clean, parse_money, soup


def scrape(client: HttpClient) -> ScrapeResult:
    """Scan a few publicly accessible boards/search pages without login."""
    result = ScrapeResult(source="public_boards")

    # OfferUp public search HTML (may be JS-heavy; only keep what appears in HTML)
    offerup_url = (
        "https://offerup.com/search"
        f"?q={quote_plus('cedar fence pickets')}&delivery_param=p"
    )
    text, err = client.get_text(offerup_url)
    if err or not text:
        result.warnings.append(err or "OfferUp unavailable")
    else:
        page = soup(text)
        links = page.select("a[href*='/item/detail/'], a[href*='/item/']")
        seen = set()
        for link in links[:30]:
            href = urljoin("https://offerup.com", link.get("href", ""))
            title = clean(link.get_text())
            if not title or href in seen:
                continue
            if not any(k in title.lower() for k in ("fence", "picket", "cedar")):
                continue
            seen.add(href)
            parent_text = clean(link.parent.get_text(" ", strip=True) if link.parent else title)
            each = re.search(
                r"\$\s*([0-9]+(?:\.[0-9]{2})?)\s*(?:ea|each|/picket|per picket)",
                parent_text,
                re.I,
            )
            price = parse_money(each.group(1)) if each else None
            listed = parse_money(parent_text) if "$" in parent_text else None
            result.listings.append(
                Listing(
                    store_seller="OfferUp seller",
                    product=title,
                    condition="Marketplace listing — condition Not available online unless stated",
                    dimensions=NOT_AVAILABLE,
                    wood_type="Cedar" if "cedar" in title.lower() else NOT_AVAILABLE,
                    price_per_picket=price,
                    quantity_available=NOT_AVAILABLE,
                    city="Austin area search (exact city Not available online)",
                    pickup_delivery="Pickup / local meetup typical",
                    url=href,
                    date_checked=utc_now_iso(),
                    inventory_confidence=(
                        "confirmed_online" if price is not None else "price_listed_qty_unknown"
                    ),
                    notes=(
                        "Parsed from OfferUp public search HTML only. "
                        + (
                            f"Listed amount seen: ${listed:.2f} (may be lot total)."
                            if listed is not None and price is None
                            else "Per-picket price only set when listing text says ea/each."
                        )
                    ),
                    source="public_boards",
                    deal_category="surplus",
                )
            )
        if not seen:
            result.warnings.append(
                "OfferUp search returned no parseable item links in HTML "
                "(page may be JavaScript-rendered)."
            )

    # Facebook Marketplace intentionally skipped: requires login and is out of scope.
    result.warnings.append(
        "Facebook Marketplace skipped (login required / not publicly scrapable under project rules)."
    )
    result.warnings.append(
        "Contractor surplus / liquidation sites: only publicly readable pages are checked; "
        "no forms, logins, or CAPTCHA bypass."
    )

    # Simple public Google-free fallback: DuckDuckGo HTML lite for Austin surplus keywords
    ddg = (
        "https://html.duckduckgo.com/html/"
        f"?q={quote_plus('Austin TX cedar fence pickets clearance OR cull OR leftover OR surplus')}"
    )
    ddg_text, ddg_err = client.get_text(ddg)
    if ddg_err or not ddg_text:
        result.warnings.append(ddg_err or "DuckDuckGo HTML search unavailable")
        return result

    page = soup(ddg_text)
    for a in page.select("a.result__a")[:15]:
        title = clean(a.get_text())
        href = a.get("href") or ""
        if not title or not href:
            continue
        if not any(k in title.lower() for k in ("fence", "picket", "cedar", "lumber")):
            continue
        # Do not invent product price from search snippets
        result.listings.append(
            Listing(
                store_seller="Web search result (verify on destination page)",
                product=title,
                condition=NOT_AVAILABLE,
                dimensions=NOT_AVAILABLE,
                wood_type=NOT_AVAILABLE,
                price_per_picket=None,
                quantity_available=NOT_AVAILABLE,
                city="Austin area (from search query)",
                pickup_delivery=NOT_AVAILABLE,
                url=href,
                date_checked=utc_now_iso(),
                inventory_confidence="not_available_online",
                notes=(
                    "Search hit only — price/qty not taken from snippet. "
                    "Open URL to verify. Not counted as confirmed inventory."
                ),
                source="public_boards",
                deal_category="unknown",
            )
        )
    return result