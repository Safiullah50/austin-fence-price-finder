from __future__ import annotations

import re
from urllib.parse import quote_plus, urljoin

from ..http_client import HttpClient
from ..models import NOT_AVAILABLE, Listing, ScrapeResult, utc_now_iso
from .base import clean, parse_money, soup

QUERIES = [
    "cedar fence pickets",
    "fence pickets 6 ft",
    "dog ear pickets",
    "fence boards cedar",
    "reclaimed fence pickets",
    "fence take down",
    "used fence pickets",
    "leftover fence",
    "reclaimed fence",
    "free fence pickets",
    "fence boards free",
    "leftover cedar",
]

# Austin Craigslist sections: general for sale, free, materials
SECTIONS = [
    ("sss", "for sale"),
    ("zip", "free"),
    ("maa", "materials"),
]

DETAIL_FETCH_CAP = 20

FENCE_KEYWORDS = (
    "picket",
    "fence board",
    "fence boards",
    "dog ear",
    "dog-ear",
    "cedar fence",
    "fence take",
    "take down",
    "takedown",
    "privacy fence",
)


def scrape(client: HttpClient) -> ScrapeResult:
    result = ScrapeResult(source="craigslist")
    seen_urls: set[str] = set()
    candidates: list[dict] = []

    for section, section_label in SECTIONS:
        for query in QUERIES:
            url = (
                f"https://austin.craigslist.org/search/{section}"
                f"?query={quote_plus(query)}&sort=date"
            )
            text, err = client.get_text(url)
            if err or not text:
                result.warnings.append(
                    err or f"Empty Craigslist response for {section}/{query}"
                )
                continue

            page = soup(text)
            items = page.select(
                "li.cl-static-search-result, li.result-row, div.cl-search-result"
            )
            if not items:
                items = page.select("a.main, a.result-title, a.cl-app-anchor")

            for item in items[:40]:
                link = item if item.name == "a" else item.select_one("a")
                if not link or not link.get("href"):
                    continue
                href = urljoin("https://austin.craigslist.org/", link["href"])
                # Normalize mobile/share variants
                href = href.split("?")[0]
                if href in seen_urls:
                    continue
                title = clean(link.get_text() or item.get_text(" ", strip=True))
                if not title:
                    continue
                item_text = item.get_text(" ", strip=True)
                blob = f"{title} {item_text}".lower()
                if not any(key in blob for key in FENCE_KEYWORDS):
                    continue

                listed_amount = None
                price_el = item.select_one(
                    ".priceinfo, .result-price, .priceinfo-price, .price"
                )
                if price_el:
                    listed_amount = parse_money(price_el.get_text())
                if listed_amount is None:
                    m = re.search(r"\$\s*([0-9]+(?:\.[0-9]{2})?)", item_text)
                    if m:
                        listed_amount = parse_money(m.group(1))
                if section == "zip" and listed_amount is None:
                    listed_amount = 0.0

                seen_urls.add(href)
                candidates.append(
                    {
                        "href": href,
                        "title": title,
                        "item_text": item_text,
                        "listed_amount": listed_amount,
                        "query": query,
                        "section": section_label,
                    }
                )

    # Enrich top candidates with detail-page parsing
    detail_budget = DETAIL_FETCH_CAP
    for cand in candidates:
        detail = None
        if detail_budget > 0:
            detail = _parse_detail(client, cand["href"], result)
            detail_budget -= 1

        listing = _build_listing(cand, detail)
        result.listings.append(listing)
        # If the detail page lists multiple width@each prices, add extra rows
        # so narrower bargains (e.g. 4" @ $1.25) remain visible.
        if detail and len(detail.get("width_prices") or []) > 1:
            for wp in detail["width_prices"]:
                if listing.price_per_picket is not None and abs(
                    float(wp["price"]) - float(listing.price_per_picket)
                ) < 0.001:
                    continue
                extra = _build_listing(cand, detail)
                extra.price_per_picket = wp["price"]
                extra.dimensions = f'{wp["width_in"]:g}" wide (from listing)'
                width_label = (
                    str(int(wp["width_in"]))
                    if float(wp["width_in"]).is_integer()
                    else f'{wp["width_in"]:g}'
                )
                qm = re.search(
                    rf'{re.escape(width_label)}\s*(?:"|in)?[^\n.]{{0,80}}?'
                    r'(?:bundle\s+)?contains\s+([0-9]{1,4})\s*pickets?',
                    detail.get("body") or "",
                    re.I,
                )
                if qm:
                    extra.quantity_available = (
                        f"{qm.group(1)} (from listing text for "
                        f'{wp["width_in"]:g}" boards)'
                    )
                note_extra = (
                    f'Alternate width from same listing: {wp["width_in"]:g}" @ '
                    f'${wp["price"]:.2f} ea.'
                )
                if wp["width_in"] < 5.0:
                    note_extra += " Narrower than preferred 5.5–6 in target."
                extra.notes = f"{note_extra} {extra.notes}"
                extra.inventory_confidence = "confirmed_online"
                extra.product = f'{listing.product} [{wp["width_in"]:g}" option]'
                result.listings.append(extra)

    if not result.listings:
        result.warnings.append(
            "No Craigslist Austin fence-picket listings matched filters in this run "
            "(or Craigslist blocked/changed markup)."
        )
    else:
        result.warnings.append(
            f"Craigslist: {len(result.listings)} unique listing(s); "
            f"detail pages fetched for up to {DETAIL_FETCH_CAP}."
        )
    return result


def _parse_detail(
    client: HttpClient, url: str, result: ScrapeResult
) -> dict | None:
    text, err = client.get_text(url)
    if err or not text:
        result.warnings.append(err or f"Could not load Craigslist detail {url}")
        return None

    page = soup(text)
    title_el = page.select_one("#titletextonly, h1.postingtitle .postingtitletext, h1")
    title = clean(title_el.get_text()) if title_el else ""

    body_el = page.select_one("#postingbody, section#postingbody, .postingbody")
    body = clean(body_el.get_text(" ", strip=True)) if body_el else ""
    # Craigslist injects "QR Code Link to This Post" into body
    body = re.sub(r"QR Code Link to This Post", "", body, flags=re.I).strip()

    full = f"{title} {body}"
    place = NOT_AVAILABLE
    # Prefer map address / nearby hood
    hood = page.select_one(".postingtitlesmall, .postingtitletext small")
    if hood:
        place = clean(hood.get_text().strip(" ()"))
    loc_el = page.select_one(".mapaddress")
    if loc_el and place == NOT_AVAILABLE:
        place = clean(loc_el.get_text())

    width_prices = _extract_width_prices(full)
    per_picket = _extract_per_picket(full)
    qty = _extract_quantity(full)
    dims = _extract_dimensions(full)
    # If width-tagged prices exist, set dims/qty from the preferred width line.
    preferred_width = None
    if width_prices:
        preferred = [w for w in width_prices if 5.0 <= w["width_in"] <= 6.5]
        chosen = preferred[0] if preferred else width_prices[0]
        preferred_width = chosen["width_in"]
        dims = f'{chosen["width_in"]:g}" wide (from listing)'
        width_label = (
            str(int(chosen["width_in"]))
            if float(chosen["width_in"]).is_integer()
            else f'{chosen["width_in"]:g}'
        )
        # Quantity near that width, e.g. '6" bundle contains 350 pickets'
        qm = re.search(
            rf'{re.escape(width_label)}\s*(?:"|in)?[^\n.]{{0,80}}?'
            r'(?:bundle\s+)?contains\s+([0-9]{1,4})\s*pickets?',
            full,
            re.I,
        )
        if qm:
            qty = (
                f"{qm.group(1)} (from listing text for "
                f'{chosen["width_in"]:g}" boards)'
            )
    wood = (
        "Cedar"
        if "cedar" in full.lower()
        else (
            "Pressure-treated"
            if re.search(r"\b(pressure[- ]treated|treated pine|pt pine)\b", full, re.I)
            else NOT_AVAILABLE
        )
    )
    condition = _extract_condition(full)

    posted_price = None
    price_el = page.select_one(".price, .postingtitletext .price")
    if price_el:
        posted_price = parse_money(price_el.get_text())
    if posted_price is None and re.search(r"\bfree\b", full, re.I):
        posted_price = 0.0

    width_notes = ""
    if width_prices:
        parts = [f'{w["width_in"]:g}" @ ${w["price"]:.2f} ea' for w in width_prices]
        width_notes = " Width-priced options on listing: " + "; ".join(parts) + "."
        if preferred_width is not None and preferred_width < 5.0:
            width_notes += " Selected price is narrower than preferred 5.5–6 in target."
        elif preferred_width is not None:
            width_notes += f' Using {preferred_width:g}" price (preferred width).'

    return {
        "title": title or None,
        "body": body,
        "city": place,
        "per_picket": per_picket,
        "quantity": qty,
        "dimensions": dims,
        "wood_type": wood,
        "condition": condition,
        "posted_price": posted_price,
        "width_notes": width_notes,
        "width_prices": width_prices,
        "fetched": True,
    }


def _extract_width_prices(text: str) -> list[dict]:
    """Parse patterns like '6\" $2.00 ea' or '4\" $1.25 ea'."""
    found: list[dict] = []
    for m in re.finditer(
        r"([0-9]+(?:\.[0-9]+)?)\s*(?:\"|''|in(?:ch(?:es)?)?)\s*"
        r"\$?\s*([0-9]+(?:\.[0-9]{2})?)\s*(?:ea\.?|each|/picket|per picket)",
        text,
        re.I,
    ):
        width = float(m.group(1))
        price = parse_money(m.group(2))
        if price is None:
            continue
        found.append({"width_in": width, "price": price, "span": m.group(0)})
    return found


def _extract_per_picket(text: str) -> float | None:
    # Prefer ~5.5–6" board prices when width-tagged each-prices exist.
    width_prices = _extract_width_prices(text)
    if width_prices:
        preferred = [w for w in width_prices if 5.0 <= w["width_in"] <= 6.5]
        if preferred:
            return preferred[0]["price"]
        return width_prices[0]["price"]

    patterns = [
        r"\$\s*([0-9]+(?:\.[0-9]{2})?)\s*(?:ea\.?|each|/picket|per picket|a picket|per board|/board)",
        r"([0-9]+(?:\.[0-9]{2})?)\s*(?:dollars?\s+)?(?:ea\.?|each)\b",
        r"(?:ea\.?|each|/picket|per picket)\s*[:=]?\s*\$?\s*([0-9]+(?:\.[0-9]{2})?)",
        r"\$\s*([0-9]+(?:\.[0-9]{2})?)\s*(?:per|/)\s*(?:picket|board|pc|piece)",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            return parse_money(m.group(1))
    # Free pickets
    if re.search(r"\bfree\b.*\b(picket|fence board|fence boards)\b", text, re.I) or re.search(
        r"\b(picket|fence board|fence boards)\b.*\bfree\b", text, re.I
    ):
        return 0.0
    return None


def _extract_quantity(text: str) -> str:
    patterns = [
        r"\b([0-9]{1,4})\s*(?:\+?\s*)?(?:pickets?|boards?|pcs?|pieces?)\b",
        r"\b(?:about|approx\.?|approximately|around)\s*([0-9]{1,4})\b",
        r"\bqty[:\s]+([0-9]{1,4})\b",
        r"\b([0-9]{1,4})\s*available\b",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            return f"{m.group(1)} (from listing text)"
    return NOT_AVAILABLE


def _extract_dimensions(text: str) -> str:
    m = re.search(
        r"\b([0-9]+(?:\.[0-9]+)?)\s*(?:'|ft|foot|feet)\b"
        r".{0,20}\b([0-9]+(?:\.[0-9]+)?)\s*(?:\"|in|inch)?",
        text,
        re.I,
    )
    if m:
        return clean(m.group(0))
    m = re.search(r"\b1\s*x\s*6\s*x\s*6\b|\b6\s*'?\s*dog\s*ear\b|\b5\.5\s*x\s*6\b", text, re.I)
    if m:
        return clean(m.group(0))
    return NOT_AVAILABLE


def _extract_condition(text: str) -> str:
    lower = text.lower()
    tags = []
    for word, label in [
        ("reclaimed", "reclaimed"),
        ("used", "used"),
        ("take down", "fence take-down"),
        ("takedown", "fence take-down"),
        ("leftover", "leftover"),
        ("extra", "extra/surplus"),
        ("surplus", "surplus"),
        ("new", "new"),
        ("free", "free"),
    ]:
        if word in lower:
            tags.append(label)
    if tags:
        # preserve order, unique
        seen = []
        for t in tags:
            if t not in seen:
                seen.append(t)
        return ", ".join(seen)
    return "Condition Not available online"


def _build_listing(cand: dict, detail: dict | None) -> Listing:
    title = cand["title"]
    listed = cand["listed_amount"]
    blob = f"{title} {cand['item_text']}".lower()

    per_picket = None
    each = re.search(
        r"\$\s*([0-9]+(?:\.[0-9]{2})?)\s*(?:ea|each|/picket|per picket)",
        cand["item_text"],
        re.I,
    )
    if each:
        per_picket = parse_money(each.group(1))

    qty = NOT_AVAILABLE
    dims = NOT_AVAILABLE
    city = "Austin metro (listing locality Not available online)"
    wood = "Cedar" if "cedar" in blob else (
        "Pressure-treated" if "treated" in blob or "pt " in blob else NOT_AVAILABLE
    )
    condition = _extract_condition(blob)
    notes_parts = []

    if detail:
        if detail.get("title"):
            title = detail["title"]
        if detail.get("per_picket") is not None:
            per_picket = detail["per_picket"]
            notes_parts.append("Per-picket price parsed from listing detail page.")
        if detail.get("quantity"):
            qty = detail["quantity"]
        if detail.get("dimensions") and detail["dimensions"] != NOT_AVAILABLE:
            dims = detail["dimensions"]
        if detail.get("city") and detail["city"] != NOT_AVAILABLE:
            city = detail["city"]
        if detail.get("wood_type") and detail["wood_type"] != NOT_AVAILABLE:
            wood = detail["wood_type"]
        if detail.get("condition"):
            condition = detail["condition"]
        if detail.get("posted_price") is not None:
            listed = detail["posted_price"]
        if detail.get("width_notes"):
            notes_parts.append(detail["width_notes"].strip())
        notes_parts.append("Detail page fetched.")
    else:
        notes_parts.append("Search-result only (detail page not fetched or failed).")

    if per_picket is None:
        notes_parts.append(
            "Per-picket price Not available online unless listing text states ea/each/per picket. "
            "Listed amount may be a lot/bundle total."
        )
    elif not any("Per-picket price parsed" in n for n in notes_parts):
        notes_parts.append("Per-picket price parsed from search-result text.")

    if listed is not None:
        notes_parts.append(f"Listed amount seen: ${listed:.2f}.")
    notes_parts.append(f"Search query: {cand['query']} ({cand['section']}).")

    # Free section with $0
    if cand["section"] == "free" and per_picket is None and (listed == 0.0 or listed is None):
        # Only set $0/picket if detail/body supports free pickets; otherwise leave unknown
        if detail and detail.get("per_picket") == 0.0:
            per_picket = 0.0
        elif re.search(r"\bfree\b", title, re.I):
            # Title says free but may be free lot — still mark 0 only with free keyword + picket
            if any(k in title.lower() for k in ("picket", "fence board", "fence")):
                per_picket = 0.0
                notes_parts.append(
                    "Treated as $0/picket from free-section title containing free + fence/picket; "
                    "confirm quantity/condition on listing."
                )

    deal = "used"
    if "free" in condition.lower() or per_picket == 0.0:
        deal = "surplus"
    elif any(w in condition.lower() for w in ("reclaimed", "used", "take-down")):
        deal = "used"
    else:
        deal = "surplus"

    confidence = (
        "confirmed_online"
        if per_picket is not None
        else "price_listed_qty_unknown"
    )

    return Listing(
        store_seller="Craigslist Austin seller",
        product=title,
        condition=condition,
        dimensions=dims,
        wood_type=wood,
        price_per_picket=per_picket,
        quantity_available=qty,
        city=city,
        pickup_delivery="Pickup typical for Craigslist",
        url=cand["href"],
        date_checked=utc_now_iso(),
        inventory_confidence=confidence,
        notes=" ".join(notes_parts),
        source="craigslist",
        deal_category=deal,
    )
