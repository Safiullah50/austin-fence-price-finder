from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http_client import HttpClient
from ..models import NOT_AVAILABLE, Listing, ScrapeResult, utc_now_iso
from .base import clean, parse_money, soup

DDG_QUERIES = [
    "Austin TX fence pickets price site:.com lumber OR fence supply",
    "Pflugerville OR Round Rock cedar dog ear pickets price",
    "Austin TX fence material sales cedar pickets price list",
    "84 Lumber Austin cedar fence picket",
]


def scrape(client: HttpClient) -> ScrapeResult:
    result = ScrapeResult(source="local_yards")
    seen: set[str] = set()

    # DuckDuckGo HTML → follow promising public links and only record prices
    # when a dollar amount is clearly on the destination page.
    for query in DDG_QUERIES:
        ddg = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        text, err = client.get_text(ddg)
        if err or not text:
            result.warnings.append(err or f"DDG unavailable for: {query}")
            continue

        page = soup(text)
        for a in page.select("a.result__a")[:12]:
            title = clean(a.get_text())
            href = a.get("href") or ""
            if not title or not href or href in seen:
                continue
            lower = f"{title} {href}".lower()
            if not any(
                k in lower
                for k in ("fence", "picket", "cedar", "lumber", "building supply")
            ):
                continue
            # Skip known already-covered domains to reduce noise
            if any(
                d in href
                for d in (
                    "lbsaustin.com",
                    "vikingfence.com",
                    "mccoys.com",
                    "lowes.com",
                    "homedepot.com",
                    "craigslist.org",
                    "facebook.com",
                    "austinhabitat.org",
                )
            ):
                continue

            seen.add(href)
            _probe_destination(client, result, title, href)

    # Always emit call-note rows for common yards when no public picket price found
    covered_stores = {x.store_seller for x in result.listings if x.price_per_picket is not None}
    for stub in [
        (
            "84 Lumber",
            "https://www.84lumber.com/",
            "Austin-area store locator on site; cedar picket SKU/price not confirmed on homepage.",
        ),
        (
            "Local fence material yards (misc)",
            "https://html.duckduckgo.com/html/?q=Austin+TX+fence+material+sales+cedar+pickets",
            "No additional public picket price lists confirmed beyond probe results this run.",
        ),
    ]:
        store, url, note = stub
        if store in covered_stores:
            continue
        # Only add stub if we didn't already add a priced or probed row for that store name
        if any(store.lower() in x.store_seller.lower() for x in result.listings):
            continue
        result.listings.append(
            Listing(
                store_seller=store,
                product="6-ft cedar / wood fence pickets",
                condition=NOT_AVAILABLE,
                dimensions=NOT_AVAILABLE,
                wood_type=NOT_AVAILABLE,
                price_per_picket=None,
                quantity_available=NOT_AVAILABLE,
                city="Austin metro",
                pickup_delivery="In-yard pickup typical",
                url=url,
                date_checked=utc_now_iso(),
                inventory_confidence="not_available_online",
                notes=note + " Cull/clearance usually unpublished.",
                source="local_yards",
                deal_category="unknown",
            )
        )

    if not any(x.price_per_picket is not None for x in result.listings):
        result.warnings.append(
            "local_yards: no additional publicly priced picket SKUs confirmed this run."
        )
    return result


def _probe_destination(
    client: HttpClient, result: ScrapeResult, search_title: str, url: str
) -> None:
    text, err = client.get_text(url)
    if err or not text:
        result.warnings.append(err or f"Could not open {url}")
        result.listings.append(
            Listing(
                store_seller="Local web listing (unverified destination)",
                product=search_title,
                condition=NOT_AVAILABLE,
                dimensions=NOT_AVAILABLE,
                wood_type=NOT_AVAILABLE,
                price_per_picket=None,
                quantity_available=NOT_AVAILABLE,
                city="Austin area (from search)",
                pickup_delivery=NOT_AVAILABLE,
                url=url,
                date_checked=utc_now_iso(),
                inventory_confidence="not_available_online",
                notes="Search hit; destination page not readable. Price/qty not invented.",
                source="local_yards",
                deal_category="unknown",
            )
        )
        return

    page = soup(text)
    page_text = page.get_text(" ", strip=True)
    lower = page_text.lower()
    if not any(k in lower for k in ("picket", "fence board", "dog ear", "dog-ear")):
        # Keep as tip only if page is clearly a lumber/fence supplier with cedar
        if not (("cedar" in lower or "fence" in lower) and "lumber" in lower):
            return
        result.listings.append(
            Listing(
                store_seller=clean(page.title.string) if page.title and page.title.string else search_title,
                product=search_title,
                condition=NOT_AVAILABLE,
                dimensions=NOT_AVAILABLE,
                wood_type="Cedar" if "cedar" in lower else NOT_AVAILABLE,
                price_per_picket=None,
                quantity_available=NOT_AVAILABLE,
                city="Austin area (verify)",
                pickup_delivery=NOT_AVAILABLE,
                url=url,
                date_checked=utc_now_iso(),
                inventory_confidence="not_available_online",
                notes=(
                    "Supplier/search page opened but no fence-picket price found in HTML. "
                    "Not inventing a price."
                ),
                source="local_yards",
                deal_category="unknown",
            )
        )
        return

    # Look for explicit picket + price near each other
    per = None
    m = re.search(
        r"\$\s*([0-9]+(?:\.[0-9]{2})?)\s*(?:ea|each|/picket|per picket)",
        page_text,
        re.I,
    )
    if m:
        per = parse_money(m.group(1))
    if per is None:
        # e.g. "Dog Ear Picket .... $2.49"
        m = re.search(
            r"(?:dog\s*ear|fence)\s*picket[^\n\$]{0,80}\$\s*([0-9]+(?:\.[0-9]{2})?)",
            page_text,
            re.I,
        )
        if m:
            per = parse_money(m.group(1))

    store = clean(page.title.string) if page.title and page.title.string else search_title
    h1 = page.select_one("h1")
    product = clean(h1.get_text()) if h1 else search_title

    result.listings.append(
        Listing(
            store_seller=store[:80],
            product=product[:120],
            condition="As published on supplier page",
            dimensions=NOT_AVAILABLE,
            wood_type="Cedar" if "cedar" in lower else (
                "Pressure-treated" if "treated" in lower else NOT_AVAILABLE
            ),
            price_per_picket=per,
            quantity_available=NOT_AVAILABLE,
            city="Austin area (verify on page)",
            pickup_delivery="In-yard pickup typical",
            url=url,
            date_checked=utc_now_iso(),
            inventory_confidence=(
                "price_listed_qty_unknown" if per is not None else "not_available_online"
            ),
            notes=(
                "Probed from public search → destination HTML. "
                + (
                    "Per-picket/each price found on page."
                    if per is not None
                    else "Picket mentioned but no clear each-price; not inventing."
                )
            ),
            source="local_yards",
            deal_category="retail" if per is not None else "unknown",
        )
    )
