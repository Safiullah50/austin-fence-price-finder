from __future__ import annotations

from ..config import RESTORE_LOCATIONS_URL, RESTORE_WOOD_URL
from ..http_client import HttpClient
from ..models import NOT_AVAILABLE, Listing, ScrapeResult, utc_now_iso


def scrape(client: HttpClient) -> ScrapeResult:
    result = ScrapeResult(source="restore")
    wood_text, wood_err = client.get_text(RESTORE_WOOD_URL)
    loc_text, loc_err = client.get_text(RESTORE_LOCATIONS_URL)

    if wood_err:
        result.errors.append(wood_err)
    if loc_err:
        result.warnings.append(loc_err)

    mentions_cedar = bool(wood_text and "cedar" in wood_text.lower())
    mentions_1x6 = bool(wood_text and ("1×6" in wood_text or "1x6" in wood_text.lower()))

    notes = (
        "ReStore wood page says inventory can include lumber (common sizes such as 2x4, 1x6, 4x4) "
        "and cedar, but inventory changes quickly. No priced cedar dog-ear picket SKUs were published "
        "on the checked pages. Treat as in-store-only / unconfirmed for pickets."
    )
    if not mentions_cedar and not wood_err:
        notes = (
            "Wood page loaded but expected cedar/1x6 wording was not found as expected. "
            "No priced picket listings published online."
        )

    for store_seller, city, phone, hours, address in [
        (
            "Austin Habitat for Humanity ReStore – Northwest (Lake Creek)",
            "Austin (Northwest)",
            "512-367-5795",
            "Mon-Sat 10am-7pm; Sun 11am-6pm",
            "13804 N US-183, Austin, TX 78750",
        ),
        (
            "Austin Habitat for Humanity ReStore – South (Ben White)",
            "Austin (South)",
            "512-478-2165",
            "Mon-Sat 9am-8pm; Sun 11am-6pm",
            "500 W Ben White Blvd, Austin, TX 78704",
        ),
    ]:
        result.listings.append(
            Listing(
                store_seller=store_seller,
                product="Cedar / 1x6 lumber category (no dog-ear picket SKU online)",
                condition="Possibly donated/overstock/used — not confirmed online",
                dimensions="Possibly ~1x6 / 6 ft — Not available online",
                wood_type="Cedar mentioned as category" if mentions_cedar else NOT_AVAILABLE,
                price_per_picket=None,
                quantity_available=NOT_AVAILABLE,
                city=city,
                pickup_delivery="In-store pickup only",
                url=RESTORE_WOOD_URL,
                date_checked=utc_now_iso(),
                inventory_confidence="in_store_only_unconfirmed",
                notes=f"{notes} Address: {address}. Phone: {phone}. Hours: {hours}.",
                source="restore",
                deal_category="surplus",
            )
        )

    # Explicitly record that online shop was not found to list pickets
    shop_text, shop_err = client.get_text("https://shopaustinrestore.com/")
    if shop_err:
        result.warnings.append(f"Online shop: {shop_err}")
    elif shop_text and "picket" not in shop_text.lower() and "fence" not in shop_text.lower():
        result.warnings.append(
            "shopaustinrestore.com homepage did not expose fence picket products in HTML checked."
        )
    if loc_text:
        result.warnings.append(f"Locations page checked: {RESTORE_LOCATIONS_URL}")
    if mentions_1x6:
        result.warnings.append("Wood page mentions 1x6 as a common lumber size category.")
    return result