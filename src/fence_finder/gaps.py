from __future__ import annotations

"""Call-only / manual channels that rarely publish cull/leftover inventory online."""

CALL_ONLY_GAPS = [
    {
        "Channel": "Austin Habitat ReStore – Northwest (Lake Creek)",
        "Why cheap": "Donated/contractor leftovers; inventory changes daily",
        "Action": "Call 512-367-5795 / visit 13804 N US-183",
        "Online status": "No priced dog-ear picket SKUs online",
        "Manual search tip": "Ask for cedar fence boards / 1x6x6 pickets / cull",
    },
    {
        "Channel": "Austin Habitat ReStore – South (Ben White)",
        "Why cheap": "Donated/overstock building materials",
        "Action": "Call 512-478-2165 / visit 500 W Ben White Blvd",
        "Online status": "No priced dog-ear picket SKUs online",
        "Manual search tip": "Ask lumber/yard for usable cedar pickets",
    },
    {
        "Channel": "Legacy Builder Supply Austin",
        "Why cheap": "Seconds, damaged bundles, contractor pricing",
        "Action": "Call 512-766-3471 (Pflugerville)",
        "Online status": "Retail list online; cull not published",
        "Manual search tip": "Ask for seconds/overstock/returns on 5/8x5.5x6 DE cedar",
    },
    {
        "Channel": "Viking Fence – North / SE material yards",
        "Why cheap": "Downfall, seconds, rejects, leftover cedar",
        "Action": "Call 737-313-0394 (Gray Blvd) or 512-777-2900 (Mustang Ridge)",
        "Online status": "Promo prices may be outdated; qty not online",
        "Manual search tip": "Ask for 6-ft downfall/seconds/damaged bundles",
    },
    {
        "Channel": "McCoy's Building Supply – Austin South",
        "Why cheap": "Cull / discount / damaged pile",
        "Action": "Call lumberyard 512-385-3866 (6200 Burleson Rd)",
        "Online status": "Retail SKUs online; cull not published",
        "Manual search tip": "Ask for cull/clearance cedar dog-ear pickets",
    },
    {
        "Channel": "Facebook Marketplace (manual)",
        "Why cheap": "Fence take-downs, leftovers, free piles",
        "Action": "Search in Facebook app/site (login required — not scraped)",
        "Online status": "Skipped by tool (login)",
        "Manual search tip": "fence pickets, fence take down, leftover cedar, free fence",
    },
    {
        "Channel": "Nextdoor (manual)",
        "Why cheap": "Neighbors removing fences / free lumber",
        "Action": "Search Nextdoor (login required — not scraped)",
        "Online status": "Skipped by tool (login)",
        "Manual search tip": "fence pickets, fence take down, free cedar boards",
    },
]

CALL_SCRIPT = (
    "I'm looking for cheap 1×6×6 cedar dog-ear fence pickets. Do you have any "
    "customer returns, contractor leftovers, overstock, seconds, damaged bundles, "
    "cull lumber, or clearance pickets? I don't mind cosmetic defects if they're usable."
)
