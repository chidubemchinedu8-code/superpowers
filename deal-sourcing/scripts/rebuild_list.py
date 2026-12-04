"""Rebuild the screened Cleveland list from the sheet of record.

out/ is gitignored and does not survive between sessions. The Google Sheet is
the backup of record, so this script reconstructs the working CSV from rows
read live off the sheet. Data below was transcribed from a live A4:J71 read on
2026-12-04; re-verify against the sheet before trusting it.

Usage: python3 scripts/rebuild_list.py
Writes: out/cleveland_rows_rebuilt_2026-12-04.csv
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (rank, address, zip, price, beds, baths, sqft, $/sqft, condition, status)
REVIEW = [
    (1, "4146 E 106th St", "44105", "23900", "4", "2", "2034", "$12", "Needs renovation. Ongoing renovations.", "Active"),
    (2, "8100 Simon Ave", "44103", "25000", "4", "2", "2099", "$12", "Investor special duplex, fixer-upper.", "UNVERIFIED"),
    (3, "3641 E 104th St", "44105", "25900", "2", "1", "868", "$30", "", "Active"),
    (4, "3887 E 54th St", "44105", "29900", "3", "2", "", "", "", "Active"),
    (5, "3531 E 104th St", "44105", "30000", "", "", "", "", "", "Active"),
    (6, "3641 E 106th St", "44105", "39900", "4", "2", "", "", "4/2 under 45k. Union-Miles. Keller Williams Greater Metropolitan.", "PENDING"),
    (7, "3389 Martin Luther King Jr Dr", "44104", "47000", "3", "1", "2100", "$22", "Complete renovation. Cash or hard money only. $18K price drop.", "Active"),
    (8, "3858 E 72nd St", "44105", "29000", "4", "2", "2756", "", "Fixer-upper. Cut 49,000 to 29,000.", "PENDING"),
    (9, "13002 Maplerow Ave", "44105", "49900", "3", "1", "1404", "$36", "", "PENDING"),
    (10, "13302 Durkee Ave", "44105", "115000", "3", "1", "832", "", "RENOVATED. Section 8 approved with management in place. MLSNOW 5223680.", "SOLD"),
    (11, "7611 Marble Ave", "44105", "55000", "4", "2", "1700", "$32", "", "Active"),
    (12, "7115 Park Ave", "44105", "56000", "3", "1", "1281", "$44", "", "Active"),
    (13, "13614 Benwood Ave", "44105", "59000", "4", "2", "1536", "$38", "", "Active"),
    (14, "4273 E 136th St", "44105", "59500", "3", "1", "1316", "$45", "", "PENDING"),
    (15, "13709 Durkee Ave", "44105", "59900", "3", "1", "788", "$76", "", "Active"),
    (16, "12503 Marston Ave", "44105", "60000", "5", "2", "1632", "$37", "", "Active"),
    (17, "3204 W 86th St", "44102", "60000", "3", "1", "1927", "$31", "Fixer. Sold Jul 2026 at 60000, relisted at same price.", "SOLD"),
    (18, "3659 E 104th St", "44105", "62500", "2", "1", "", "", "Tenant-occupied at 665/mo.", "Active"),
    (19, "4667 Avery Ave", "44127", "65800", "3", "1", "1363", "$48", "", "Active"),
    (20, "3619 E 76th St", "44105", "69000", "6", "2", "2753", "$25", "Side-by-side duplex, gutted to studs. NEW ROOF, new front porch, rebuilt rear porch already done.", "Active"),
    (21, "3654 E 53rd St", "44105", "69000", "5", "2", "", "", "Triplex with storefront. Two 1-bed units upstairs already rented.", "Active"),
    (22, "9702 Parkview Ave", "44104", "69900", "5", "", "", "", "Investor special. Large brick duplex, value-add.", "Active"),
    (23, "9915 Raymond Ave", "44104", "75000", "3", "1.5", "", "", "Investor opportunity.", "Active"),
    (24, "3123 Mapledale Ave", "44109", "76000", "3", "1", "1528", "$50", "Fixer-upper, functional layout, sunroom.", "SOLD"),
    (25, "2175 W 106th St", "44102", "78000", "2", "1", "826", "$94", "", "Active"),
    (26, "806 E 100th St", "44108", "79000", "4", "4", "4000", "$20", "Four-unit. Listed 6 days on Zillow.", "SOLD"),
    (27, "3525 E 110th St", "44105", "80000", "3", "1", "1584", "$51", "Vacant colonial. Newer bathroom updates. Garage door needs repair. As-is.", "Active"),
    (28, "4097 E 127th St", "44105", "84900", "5", "3", "1898", "$45", "Modern updates, glass block windows.", "Active"),
    (29, "710 Linn Dr", "44108", "85000", "4", "2", "", "", "Glenville.", "Active"),
    (30, "7428 Ottawa Rd", "44105", "85500", "4", "2", "", "", "Union-Miles.", "Active"),
    (31, "9501 Anderson Ave", "44105", "87900", "3", "1.5", "1200", "$73", "", "Active"),
    (32, "9908 Bessemer Ave", "44104", "88500", "4", "1", "", "", "Central.", "Active"),
    (33, "12806 Harvard Ave", "44105", "88990", "3", "1", "1352", "$66", "Needs repairs and updates.", "Active"),
    (34, "3185 W 58th St", "44102", "89000", "5", "2", "2290", "$39", "Duplex 3/1 + 2/1. In need of SUBSTANTIAL renovation. Cash offers only. Short sale subject to approval.", "Active"),
    (35, "3568 E 114th St", "44105", "89900", "4", "2", "2200", "$41", "Duplex, tenant-occupied month-to-month. Seller states 12-18K needed post-vacancy.", "Active"),
    (36, "7213 Park Ave", "44105", "90000", "5", "2", "", "", "Needs renovation. Sold AS-IS.", "Active"),
    (37, "3357 W 91st St", "44102", "92990", "3", "1", "883", "$105", "", "Active"),
    (38, "3237 W 30th St", "44109", "93000", "4", "1", "1204", "$77", "", "Active"),
    (39, "11709 Lenacrave Ave", "44105", "95000", "6", "2", "", "", "Old Brooklyn.", "Active"),
    (40, "12010 Farringdon Ave", "44105", "95000", "2", "1", "900", "$106", "", "Active"),
    (41, "12727 Benwood Ave", "44105", "97000", "4", "3", "", "", "Fully occupied two-family. AS-IS. No showings until accepted offer.", "Active"),
    (42, "4403 Fenwick Ave", "44113", "98900", "4", "2", "1710", "$58", "Ohio City / Gordon Square. Sold as-is, RENOVATION PLANS INCLUDED. Central air. Taxes $361-684/yr.", "Active"),
    (43, "3216 W 95th St", "44102", "99900", "3", "1", "1440", "$69", "Priced to sell. Customization opportunity.", "Active"),
    (44, "3749 E 69th St", "44105", "99900", "3", "1", "2490", "$40", "", "Active"),
    (45, "11502 Fairport Ave", "44108", "189900", "5", "3", "", "", "RENOVATED triplex, 3x2 bed. New roof 2026, rewired, new furnaces and HWT, separately metered.", "PENDING"),
    (46, "2166 W 93rd St", "44102", "110000", "3", "1", "1342", "$82", "Updated 3/2. Refreshed.", "Active"),
    (47, "10209 Elwell Ave", "44104", "110000", "4", "1", "", "", "Renovated, vacant, immediate possession.", "Active"),
    (48, "3408 Paris Ave", "44109", "115000", "5", "2", "1894", "$61", "Sold strictly as-is as part of an estate.", "Active"),
    (49, "4101 Germaine Ave", "44109", "124900", "2", "1", "804", "$155", "Estate sale. Sold strictly as-is.", "Active"),
    (50, "3305 W 33rd St", "44109", "130000", "4", "", "", "", "Duplex, 2/1 per unit. Sold AS-IS, seller will make no repairs.", "Active"),
    (51, "9514 Silk Ave", "44102", "139000", "3", "1", "1733", "$80", "Fixer. Upstairs already gutted. New roof 2026, new garage. Vacant.", "Active"),
    (52, "3552 W 45th St", "44102", "150000", "3", "1", "1341", "$112", "Ranch, solid bones, mostly cosmetic. Sold as-is.", "Active"),
    (53, "3646 Independence Rd", "44105", "75000", "3", "1", "", "", "Distressed, needs FULL rehabilitation. MLSNOW 5219490 / 5176856.", "Active"),
]

# (address, zip, price, beds, baths, sqft, $/sqft, condition, status)
REJECT = [
    ("8111 Force Ave", "44105", "39900", "3", "1", "624", "$64", "Investor/rehab. Sold AS-IS.", "Active"),
    ("10111 Gibson Ave", "44105", "45000", "4", "2", "1632", "$28", "Needs TLC. Glass block basement windows.", "Active"),
    ("3325 E 49th St", "44127", "65000", "3", "1", "", "", "Investor/renovation. Sold strictly as-is.", "Active"),
    ("3315 W 58th St", "44102", "69000", "2", "1", "1024", "$67", "Fixer. Basement missing mechanicals. Extra lot included.", "PENDING"),
    ("11205 Continental Ave", "44104", "72999", "3", "1", "1360", "$54", "Needs rent-ready repairs. Fixer.", "PENDING"),
    ("11013 Notre Dame Ave", "44104", "75000", "4", "2", "2757", "$27", "Duplex, partially occupied. Cosmetic improvements.", "PENDING"),
    ("8006 Halle Ave", "44102", "87000", "3", "1", "1248", "$70", "Contingent per REMAX.", "PENDING"),
    ("3310 W 54th St", "44102", "90000", "3", "1", "", "", "", "UNVERIFIED"),
    ("1929 W 57th St", "44102", "100000", "3", "1", "1513", "$66", "Total gut, stripped to studs, systems unknown. Vacant.", "Active"),
    ("4368 W 28th St", "44109", "119900", "3", "1", "1440", "$83", "Needs rehab. AS-IS WHERE-IS. Seller makes no repairs or credits. Proof of funds required.", "Active"),
    ("1758 Algonac", "44112", "120000", "", "", "", "", "Duplex. No wholesalers, contract assignments, or owner financing.", "Active"),
    ("3261 W 88th St", "44102", "137500", "4", "2", "1954", "$70", "In-place rents 1842/mo. NO CREATIVE FINANCING, NO SUB TO, NO WHOLESALERS", "Active"),
    ("3424 W 117th St", "44111", "165000", "4", "2", "", "", "", "UNVERIFIED"),
    ("10313 Adelaide Ave", "44111", "165000", "4", "2", "2035", "$81", "Duplex, both units vacant. Updates needed. No repairs by seller. Listing agent is also owner.", "OFF MARKET"),
    ("3429 Martin Luther King Jr Dr", "44104", "199900", "7", "3", "2614", "$76", "Updated duplex, vacant. No wholesalers. No seller financing. No low ball offers.", "Active"),
]

# Nine addresses where the listing itself prohibits assignment or wholesaling.
# Source of truth: column K on the sheet plus the remarks quoted in column W.
ASSIGN_BLOCKED = {
    "8111 Force Ave", "10111 Gibson Ave", "3325 E 49th St", "4667 Avery Ave",
    "4368 W 28th St", "1758 Algonac", "3261 W 88th St", "1929 W 57th St",
    "3429 Martin Luther King Jr Dr",
}
# Two more that survive screening but cannot be wholesaled for a different reason.
SHORT_SALE = {"3185 W 58th St"}
NO_ASSIGN_REMARKS = {"9501 Anderson Ave"}

COLS = ["id", "address", "zip", "price", "beds", "baths", "sqft", "ppf", "condition_note",
        "status_verified", "assignment_screen", "agent", "brokerage", "phone", "email",
        "mls", "confidence", "verdict", "reason", "batch"]


def main():
    agents_path = os.path.join(HERE, "data", "agents", "cleveland_agents.json")
    with open(agents_path) as fh:
        agents = json.load(fh)

    rows = []
    for rank, addr, zp, price, bd, ba, sq, ppf, cond, status in REVIEW:
        a = agents.get(addr, {})
        rows.append(dict(
            id=f"CLE-{zp}-{rank:03d}", address=addr, zip=zp, price=price, beds=bd,
            baths=ba, sqft=sq, ppf=ppf, condition_note=cond, status_verified=status,
            assignment_screen=("BLOCKED" if addr in ASSIGN_BLOCKED | SHORT_SALE | NO_ASSIGN_REMARKS
                              else "clean"),
            agent=a.get("agent", ""), brokerage=a.get("brokerage", ""),
            phone=a.get("phone", ""), email=a.get("email", ""), mls=a.get("mls", ""),
            confidence="", verdict="REVIEW", reason="", batch=""))
    for addr, zp, price, bd, ba, sq, ppf, cond, status in REJECT:
        rows.append(dict(
            id="", address=addr, zip=zp, price=price, beds=bd, baths=ba, sqft=sq,
            ppf=ppf, condition_note=cond, status_verified=status,
            assignment_screen="BLOCKED" if addr in ASSIGN_BLOCKED else "",
            agent="", brokerage="", phone="", email="", mls="", confidence="",
            verdict="REJECT", reason="", batch=""))

    out_dir = os.path.join(HERE, "out")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "cleveland_rows_rebuilt_2026-12-04.csv")
    with open(dest, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)

    review = sum(1 for r in rows if r["verdict"] == "REVIEW")
    print(f"wrote {len(rows)} rows ({review} REVIEW, {len(rows) - review} REJECT) -> {dest}")


if __name__ == "__main__":
    main()
