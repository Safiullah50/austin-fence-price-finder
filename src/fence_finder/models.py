from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


NOT_AVAILABLE = "Not available online"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class Listing:
    """One published or explicitly unpublished fence-picket result."""

    store_seller: str
    product: str
    condition: str
    dimensions: str
    wood_type: str
    price_per_picket: Optional[float]
    quantity_available: str
    city: str
    pickup_delivery: str
    url: str
    date_checked: str
    inventory_confidence: str
    # confirmed_online | price_listed_qty_unknown | not_available_online | in_store_only_unconfirmed
    notes: str = ""
    source: str = ""
    search_area: str = "Austin metro"
    deal_category: str = "retail"  # retail | clearance | seconds | cull | surplus | used | unknown

    def price_sort_key(self) -> float:
        if self.price_per_picket is None:
            return float("inf")
        return float(self.price_per_picket)

    def to_row(self) -> dict[str, Any]:
        price = (
            f"{self.price_per_picket:.2f}"
            if self.price_per_picket is not None
            else NOT_AVAILABLE
        )
        return {
            "Store/seller": self.store_seller,
            "Product": self.product,
            "Condition": self.condition or NOT_AVAILABLE,
            "Dimensions": self.dimensions or NOT_AVAILABLE,
            "Wood type": self.wood_type or NOT_AVAILABLE,
            "Price per picket": price,
            "Quantity available": self.quantity_available or NOT_AVAILABLE,
            "City": self.city or NOT_AVAILABLE,
            "Pickup/delivery": self.pickup_delivery or NOT_AVAILABLE,
            "Direct product/listing URL": self.url or NOT_AVAILABLE,
            "Date checked": self.date_checked,
            "Inventory confidence": self.inventory_confidence,
            "Deal category": self.deal_category,
            "Notes": self.notes,
            "Source": self.source,
        }

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ScrapeResult:
    source: str
    listings: list[Listing] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)