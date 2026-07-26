from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
HISTORY_DIR = DATA_DIR / "history"
LATEST_JSON = DATA_DIR / "latest.json"
LATEST_CSV = DATA_DIR / "latest.csv"
LATEST_XLSX = DATA_DIR / "latest.xlsx"

# Preferred product profile
TARGET_LENGTH_FT = 6.0
TARGET_WIDTH_IN_MIN = 5.0
TARGET_WIDTH_IN_MAX = 6.5
TARGET_PRICE = 1.50

SEARCH_AREAS = [
    "Austin",
    "Round Rock",
    "Pflugerville",
    "Manor",
    "Del Valle",
    "Georgetown",
    "Buda",
    "Kyle",
]

CRAIGSLIST_SITES = [
    ("austin", "Austin"),
    # nearby CL markets sometimes list Austin-metro pickup
]

# Known product URLs (public pages only)
MCCOYS_IMPORT_CEDAR_URL = (
    "https://www.mccoys.com/shop/p/01156555/"
    "58-in-x-5-12-in-x-6-ft-import-cedar-dog-ear-fence-picket"
)
MCCOYS_WRC_URL = (
    "https://www.mccoys.com/shop/p/011512/"
    "58-in-x-5-12-in-x-6-ft-western-red-cedar-dog-ear-fence-picket"
)
LEGACY_PICKETS_URL = (
    "https://www.lbsaustin.com/shop/category/fencing-wood-fence-pickets-2"
)
VIKING_PROMO_URL = "https://www.vikingfence.com/5-foot-cedar-fence-pickets/"
VIKING_6FT_URL = "https://www.vikingfence.com/6-foot-cedar-fence-pickets/"
RESTORE_WOOD_URL = "https://austinhabitat.org/restore/locations/wood/"
RESTORE_LOCATIONS_URL = "https://austinhabitat.org/restore/locations/"
LOWES_PRODUCT_URL = (
    "https://www.lowes.com/pd/"
    "Severe-Weather-Common-5-8-in-x-5-1-2-in-x-6-ft-Actual-0-625-in-x-5-5-in-x-6-ft-"
    "Cedar-Dog-Ear-Wood-Fence-Picket/3556636"
)
HD_PRODUCT_URL = (
    "https://www.homedepot.com/p/"
    "3-4-in-x-5-1-2-in-x-6-ft-Cedar-Dog-Ear-Kiln-Dried-Fence-Picket-2084406/305389899"
)