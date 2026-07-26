# Austin Fence Picket Price Finder

Local tool that refreshes **publicly published** prices for ~6-ft wood fence pickets around Austin, Texas.

## Goal

Find the cheapest options similar to a **1x6x6 cedar dog-ear fence picket**, with special interest in returns / leftovers / overstock / clearance / cull / seconds / reclaimed — **only when published online**.

Target price: **$1.50 or less per picket**. If none are published at that level, the report still shows the cheapest published deals above $1.50.

## Jupyter notebook

Open [`Austin_Fence_Picket_Price_Finder.ipynb`](Austin_Fence_Picket_Price_Finder.ipynb):

```bash
cd fence-price-finder
python3 -m pip install -r requirements.txt
python3 -m notebook Austin_Fence_Picket_Price_Finder.ipynb
# or: python3 -m jupyter lab Austin_Fence_Picket_Price_Finder.ipynb
```

Run cells top to bottom. Toggle `EXCLUDE_RECLAIMED_USED = True` to hide weathered take-down piles.

## One-command refresh

```bash
cd fence-price-finder
python3 -m pip install -r requirements.txt
chmod +x run.sh
./run.sh refresh
```

Other commands:

```bash
./run.sh show          # print latest saved table
./run.sh summary       # counts + cheapest priced row
./run.sh refresh --bargains
./run.sh show --bargains
./run.sh refresh --include-search-hits
```

`--bargains` focuses the terminal on used/surplus/clearance/under-target rows (full dataset is still saved). Excel also includes a **Call-Only Manual Gaps** sheet for ReStore/cull/Facebook/Nextdoor.

## Outputs

| File | Purpose |
| --- | --- |
| `data/latest.csv` | Spreadsheet-friendly latest results |
| `data/latest.xlsx` | Excel workbook |
| `data/latest.json` | Full machine-readable snapshot |
| `data/history/run-*.json` / `*.csv` | Historical runs for price-change tracking |

## Columns

Store/seller · Product · Condition · Dimensions · Wood type · Price per picket · Quantity available · City · Pickup/delivery · Direct product/listing URL · Date checked · Inventory confidence · Deal category · Notes

### Inventory confidence (important)

| Value | Meaning |
| --- | --- |
| `confirmed_online` | Price and/or quantity confirmed from a public listing page |
| `price_listed_qty_unknown` | Price published; quantity not published or not store-local |
| `in_store_only_unconfirmed` | Site says they may carry the category, but no picket price/qty online |
| `not_available_online` | Page missing, blocked, or no published price/qty |

**Returned / cull / seconds stock is often never published.** This tool will not invent it.

## Sources checked

- Legacy Builder Supply Austin
- Viking Fence
- McCoy’s
- Austin Habitat for Humanity ReStore
- Lowe’s
- Home Depot
- Craigslist Austin (for-sale + free + materials; bargain queries; detail-page parsing)
- Local yards via public search probes
- OfferUp public HTML + DuckDuckGo HTML search hits (search hits are unverified)

Skipped by design: Facebook Marketplace / Nextdoor (login), CAPTCHA bypass, form submissions, contacting sellers, purchases.

## Rules baked in

1. Do not invent prices, inventory, URLs, or availability.
2. If unpublished, show `Not available online`.
3. Do not contact sellers, submit forms, log into accounts, bypass CAPTCHAs, or circumvent restrictions.
4. Sort cheapest → most expensive (`None` / unavailable prices sink to the bottom).

## Project layout

```text
fence-price-finder/
  run.sh
  requirements.txt
  README.md
  src/fence_finder/
    __main__.py
    models.py
    http_client.py
    storage.py
    report.py
    config.py
    scrapers/
  data/
    latest.*
    history/
```
