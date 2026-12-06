# MEMPHIS ROADMAP - T1 to T6

Status: ALL TASKS COMPLETE (2026-12-04). Written to survive context loss.

## T1 - Resolve rows with no house number. DONE
Two of five resolved to live listings, two were already sold, one is unresolvable.
- Harvard Ave 38112 -> 2849 Harvard Ave. HUD case 482-416078, MLS 10206641, 2bd/2ba 1016sf.
- Carr Ave 38104 -> 1276 Carr Ave. SOLD 5/1/2026 for $105,000. Dead.
- Hanna Dr 38128 -> 3279 Hanna Dr. SOLD 5/29/2026 for $75,000. Dead.
- Christyshire Dr 38128 -> 4669 Christyshire Dr. HUD case 482-518640, MLS 10209817, 1456sf.
- Jardin Pl 38141 -> never published. Cannot be called. Marked pending, left in place.

## T2 - Verify every TAKE. DONE
Confirmed live: 57 W Frank Ave (FSBO $29,500 3bd/1ba 1147sf), 92 Silverage Ave (FSBO
$20,000), 175 W Frank Ave (MLS 10233355 $17,680), 4028 Spring Hollow Dr (MLS $55,000).
Corrected: 175 W Frank is 657sf not 900sf; 57 W Frank is 1147sf.
Dropped as condos: four Claridge House units (109 N Main St) - the SFR model cannot price them.

## T3 - Verify the THIN rows. DONE
- 707 Craft Rd 38116 REMOVED. It is vacant land (0.717 acre corner lot), not a house.
  1,100sf and 3 beds were fabricated by the earlier sourcing pass. This was the top THIN row.
- 3044 Green Rd 38109 marked conflict: $29,999 on Zillow, $55,000 on MLS/Movoto.

## T4 - Deepen 38104 and 38103. DONE
- 38104: 4 -> 10 rows. Real single-family found (1585 Court, 1468 Faxon, 345 Malvern,
  1196 Central, 1251 Lamar, 2006 Felix).
- 38103: 3 -> 5 rows. Finding: 38103 is almost entirely condo inventory. 70 condos for sale,
  median $278,000. Starter condos start around $59,900 with $415/mo HOA. Not wholesale stock.

## T5 - Settle 38125 and 38132. DONE
- 38125: 6 rows added. It is a retail market, $160,000 to $240,000. No wholesale spread.
- 38132: 0 rows, and that is correct. Zillow reports 0 homes for sale in 38132. city-data
  reports 36 households and 75 people in group quarters. It is the FedEx airport/industrial
  zone. There is no single-family housing market to work.

## T6 - Rebuild and ship. DONE
Re-ran screener on 454 rows across 26 ZIPs. Rebuilt ranked CSV and per-ZIP matrix.
36 screener tests pass.

## Definition of Done
A task is done only when the row is verified, written to the sheet, committed, and pushed.

## T7 - Second verification pass. DONE 2026-12-04
Re-checked all 11 TAKEs against live listings. Four asks were wrong.
- 3160 Range Line Ave: was $15,000, actually $85,000 (5.7x). Burnout, and the
  listing bans assignment of contract -> new status not_assignable, cannot wholesale.
- 1732 Farrington St: was $45,000, actually $10,000 (4.5x). Now the #1 deal, +$49,338.
- 3203 Seminole Rd: was $48,000, actually $90,000. Tenant occupied, not wholesale stock.
- 3497 Mayflower Ave: was ACTIVE, actually PENDING. Dead.
- Confirmed correct: 250 E Alston $25,000, 3702 Grey Rd $25,000, 2849 Harvard $38,700.
Result: TAKE 11 -> 8, of which 6 confirmed live. DEAD 20 -> 22.
Also converted 12 source files to ASCII (removed en/em dashes, >=, x, |).

## T8 - Next pass (not started)
Only 6 of 8 TAKEs are confirmed. Verify 1592 Sydney St and 2139 Lyon Ave,
then move to the NEGOTIATE band (60 rows) which has never been verified at all.

## T8 - Funding model rebuilt, NEGOTIATE band walked. DONE 2026-12-04
The user ruled out the flat $4,500 assumption: a double close is transactional
funding. Replaced the constant with atl_deals/funding.py, which prices the
funding fee (1.5%, $1,200 floor), both title policies, TN transfer tax on both
legs, two settlements, two recordings and two wires. Cost now runs $3,518 on a
$10,000 buy to $8,758 on a $150,000 buy. See docs/FUNDING.md.

Verified the last two unverified TAKEs and the top of the NEGOTIATE band:
- 1592 Sydney St: ACTIVE, $19,000 (two sources say $19,000 and $20,000).
- 2139 Lyon Ave: ACTIVE FSBO, $22,000, listed 2 days.
- 1594 Maplewood St: ACTIVE with OWNER FINANCE 10% down, 7.5%, interest only,
  5 year balloon. No transactional funding needed at all on this one.
- 1021 Chelsea Ave: ACTIVE $37,500, 90 days on market, and it is 2,304sf not
  2,000sf as previously held.
- 2352 Shasta Ave: price conflict, $39,500 on Zillow vs $49,950 on Homes.com.
- 941 Jehl Ave: DEAD twice over. Bans assignments AND is pending. The same
  seller holds 3115 Morningside, 3088 Harvester, 3522 Debby, 1571 Jackson and
  3406 Buchanan - a five property seller worth one call.
- 999 Leath St: bought for $22,500 on 6/9/2026, relisted at $49,900.

ALL 8 TAKEs now carry a live source. ACTIVE rows citywide went 9 -> 18.

## T9 - Next block (not started)
- 441 of 459 rows still unverified.
- 38118 has 51 rows and zero verified. 38114 has 48 and zero verified. Those are
  the two largest untouched blocks.
- Chase the five-property seller behind 941 Jehl Ave.
- Get a real transactional funding quote to replace FundingTerms defaults.

## T9 - 38118 and 38114 walked, five property seller found. DONE 2026-12-04
- 38118: was 51 rows and zero verified. Now 58 rows, 6 confirmed active.
  Newly live: 5022 Harrington $39,900 (tree damage), 4544 Sugar Creek $93,250,
  2705 Mcmurray $99,900, 3125 Sheffield Cv $95,000, 4801 James Kent $89,000,
  3075 Edgeware $100,000. 2988 Danville is pending.
- 38114: was 48 rows and zero verified. Now 58 rows, 10 confirmed active.
  Best lead is 1416 Alamo St, $83,000, VACANT and agent owned, was renting $975.
  Also 2729 Fizer $55,000 with a pool, down $25,000.
  2575 Rozelle is $65,000 for 2,062sf but has fire damage and is a short sale.
- The five property seller behind 941 Jehl Ave resolved to Harris & Harris
  Realty Group. Live listings confirmed: 3522 Debby $40,000 (1,474sf, best size
  per dollar in the file), 3115 Morningside $35,000 (803sf), 3088 Harvester
  $32,000 (792sf), 3406 Buchanan $85,000 (1,250sf, tenant $700). A sixth,
  1571 Jackson Ave, is in the package but priced nowhere - ask the agent.
  NOTE: this seller bans assignments outright, so any deal here is a double
  close or nothing.

ACTIVE rows citywide: 18 -> 38. Rows: 459 -> 481.

## T10 - Next block (not started)
- 417 of 481 rows still unverified, including 38106 (39 rows, zero verified)
  and 38111 (31 rows, 1 verified) which are now the largest untouched blocks.
- 38109 has 26 unverified against 4 verified.
- Call Harris & Harris for 1571 Jackson Ave pricing and for the whole package.
- Get a real transactional funding quote to replace FundingTerms defaults.

## T10 - 38106 and 38111 walked. DONE 2026-12-04
- 38106: was 39 rows, zero verified. Now 52 rows, 9 confirmed active.
  Best: 1410 Hemlock $27,000 (cheapest gut rehab, brick, newer roof, stripped
  to studs, but bans assignment), 1165 Cannon $38,000 for 1,600sf (best size
  per dollar south of the river, cash only, bans wholesalers), 1455 Doris
  $75,000 (new 220 wiring, sheetrock, ducts, insulation, 5 year roof),
  1388 Preston $65,000 after a $50,000 cut, 2219 Pratt $70,000 WITH AN ACRE
  OF LAND, 1380 Quinn $50,000 (finish job not a gut), 1355 Ethlyn $48,400
  (listing cites renovated comps $110k-$145k and rents $900-$1,300).
- 38111: was 31 rows, 1 verified. Now 40 rows, 9 confirmed active.
  Best: 530 Marianna $84,900 for 2,169sf and 5 bed (biggest house for the
  money), 3078 Chisca $95,000 near University of Memphis, 776 Newell $95,000
  (fire damaged but ALREADY GUTTED with studs repaired - demolition done),
  761 Moon $79,900 cosmetic only - the fair-condition tier.

IMPORTANT FINDING - assignment bans are widespread. Seven active listings now
carry not_assignable: 1410 Hemlock, 1165 Cannon, 1190 Cannon, 1827 S Wellington,
3246 Chisca (38106/38111) plus 941 Jehl and 3160 Range Line from earlier. These
can only ever be a double close. The screen now refuses to present them as
assignable.

ACTIVE rows citywide: 38 -> 55. Rows: 481 -> 502.

## T11 - Next block (not started)
- 417 of 502 rows still unverified.
- Largest remaining unverified blocks: 38108 (55 unverified), 38118 (51),
  38114 (47), 38106 (38), 38127 (33), 38111 (28), 38109 (26).
- 38116 has 22 rows and ZERO verified. That is now the worst-covered ZIP.
- 38134 has 8 rows and zero. 38119 has 7 and zero.
- Still need a real transactional funding quote for FundingTerms.
- Still need 1571 Jackson Ave pricing from Harris & Harris.

## T11 - 38116, 38134 and 38119 walked. DONE 2026-12-04
- 38116: 22 rows / zero verified -> 29 rows / 7 confirmed active.
  Best: 1785 Homedale $99,900 (TWO units under one roof: 3bd/2ba main
  plus a 1bd/1ba guest suite with kitchenette and no interior access,
  roof 2-3 yrs, two newer condensers), 5423 Lexie $74,900 (cut three
  times in six months from $94,900), 1619 Buxton $87,900 (brick,
  structurally sound, cosmetics only - the fair-condition tier),
  5332 Millbranch $95,000, 1640 Buxton $74,900, 1011 Haledale $120,000.
  Flagged not_assignable: 2091 and 2097 Wooden Heart, 885 Blanchard,
  5246 Lochinvar (sold 10/13/26 for $45,000, now $79,900).
  FLAG: 890 Craft Rd sqft conflicts 1,100 (our row) vs 2,999 (Zillow).
- 38134: 8 rows / zero verified -> 15 rows / 5 active. SIX of 15 are
  condos (Bartlett Highlands, Quail Valley, Crompton). Real houses:
  5191 Orangewood $49,900 for 1,802sf (BEST IN FILE - only $1,380
  short of break-even on assignment), 2892 Clearwood $68,800,
  2180 Henrietta $95,000, 2166 Thomas $110,000 on 0.73 ACRES.
- 38119: 7 rows / zero verified -> FIVE of seven are condos (Yorkshire
  Gardens units 5718/5726 Quince, Chatham Village units 1220
  Chamberlain/1228 Bristol, 2976 Kin Cv). Zero houses confirmed active.

BIG FINDING: condo contamination. 17 units citywide were being screened as
houses. All marked not_sfr. 38119 is essentially not a house market at all.

HONEST RESULT: nothing in these three ZIPs clears the 70 percent rule. 38116
tops out at PASS. 38134 and 38119 are largely DEAD. These are retail-priced
owner-occupant markets. Reporting that is the correct outcome - inventing a
TAKE here would be worse than saying no.

Rows 502 -> 516. Active 55 -> 67. DEAD 30 -> 47.

## T12 - Next block (not started)
- 402 of 516 rows still unverified.
- Largest unverified: 38108 55, 38118 51, 38114 47, 38106 38, 38127 33,
  38111 28, 38109 26.
- 38115 has 20 rows and 1 verified. 38122 has 16 and 1.
- 38134 needs 5191 Orangewood confirmed as a real house at $49,900 - that
  single phone call is the highest-value action outstanding.
- 890 Craft Rd sqft must be resolved.
- Still need a real transactional funding quote for FundingTerms.
- Still need 1571 Jackson Ave pricing from Harris & Harris.

## T12 - 38115 and 38122 walked, plus a duplicate defect fixed. DONE 2026-12-04
### THE DEFECT (this was corrupting every total since T9)
Every row added in T9, T10 and T11 duplicated a row already in the file that
had a blank status. 517 rows were really 492 properties. 25 duplicate pairs,
some disagreeing:
  1515 Semmes 900 vs 1,373 sqft | 3125 Sheffield 891 vs 1,183 sqft
  1455 Doris $55,000 vs $75,000 | 2988 Danville $128,000 vs $100,000 pending
  1355 Ethlyn 900 vs 1,000 sqft | two 3406 Buchanan rows
A duplicate shows one house twice with two different profits.
FIXED IN CODE: atl_deals/dedupe.py. Merges on normalised (address, zip),
keeps the best-status row, fills blanks from the loser, and writes any
price/size clash into remarks rather than averaging. 8 tests in
tests/test_dedupe.py. screener.main() now dedupes every run and prints the
merge count. 136 tests pass.

### CORRECTION to my own T11 claim
I called 5191 Orangewood Rd "the tightest deal at $1,380 from break-even".
That used an ASSUMED LIGHT tier. It is now confirmed: a real house, 1,802sqft,
3bd, built 1978, 0.25 acre, MLS 10232100, Mainstay Brokerage agent Michelle
Woodland-Lidster. BUT IT IS FIRE DAMAGED. The honest tier is DISTRESSED and at
that tier it does not clear. Lesson: a tier assumption can manufacture a TAKE.

- 38115: 20 rows / 1 verified -> 28 properties / 5 active / 8 CONDO.
  Only clear: 3803 S Mendenhall $33,000 1,000sqft -> THIN +$3,876.
  Best condition-tier house: 5284 Flowering Peach $59,900 for 2,508sqft 5bd.
  3814 Caravel is auction-means, exterior access only, no assignment.
- 38122: 16 rows / 1 verified -> 23 properties / 6 active / 2 condo.
  Only THIN: 934 National $85,000 - new plumbing 2025, new electrical 2025,
  joists reinforced, utilities ON, cosmetic finish only. Real TURNKEY profile.
  782 N Highland $95,000 for 2,187sqft plus a 26x22 detached workshop.

### SELLER FIND - Dean Harris, CrestCore Realty
A PACKAGE OF 10 RENTAL HOUSES, NOT SOLD SEPARATELY, no wholesaler or
assignment offers. In 38122: 3372 Buchanan $87,900 and 3640 Hazelwood $87,900.
He also carries 2091/2097 Wooden Heart, 885 Blanchard, 890 Craft and
250 E Alston (a TAKE). Single most important contact after Harris & Harris.

889 Craft Rd stays UNGRADED - 1,100 vs 2,999 sqft is a $200,000 ARV swing.

507 properties. Active 75. COVERAGE COMPLETE: all 26 ZIPs walked.

## T13 - Next block (not started)
- 371 of 507 still unverified. This is now the only real work left.
- Biggest unverified: 38108 51, 38118 46, 38114 44, 38127 33, 38106 31,
  38109 26, 38111 23.
- 38119 remains 0 verified houses - genuinely a condo market, no action.
- Loose ends: real transactional funding quote; 1571 Jackson Ave price;
  890 Craft Rd sqft; confirm 3803 S Mendenhall is a house.

## T13 - Verification pass. THREE BUGS FOUND. DONE 2026-12-04
Verified the 21 highest-value unverified rows. That exposed defects worse than
any bad listing.

### BUG 1 (CRITICAL) - unverified rows could reach TAKE
There was no gate on STATUS_UNKNOWN. 125 Lucy Ave had never been verified, has
no findable live listing, and graded TAKE at +$21,150. This violated the core
requirement that every surfaced property be verified active.
FIXED: opportunity.py now caps unverified rows at BAND_VERIFY with the reason
"status never verified". Numbers stay visible so the operator can judge whether
a confirmation call is worth it. tests/test_unverified_gate.py, 4 tests.
CONSEQUENCE: 347 rows moved into VERIFY. That is the honest classification.
TAKE stayed at the same clean 8.

### BUG 2 - listing wording read as house condition
condition.py had the bare cue "brand new", which matched "brand new listing"
in remarks. That inferred TURNKEY and cut 123 W Frank Ave's rehab from ~30/sf
to 5/sf, manufacturing a TAKE at +$20,320.
FIXED: cues narrowed to "brand new roof/hvac/windows/electrical/plumbing";
_LISTING_PHRASES (new listing, just listed, price drop, back on market, days
on market...) stripped before condition is read.
tests/test_condition_listing_noise.py, 6 tests.

### BUG 3 - duplicates (fixed in T12, still active)
25 duplicate properties merged on every screen. 533 rows -> 508 properties.

### WORST SINGLE DATA ERROR IN THE FILE
77 Vance Ave 301: screened as a HOUSE at $55,000/1,250sqft, graded VERIFY at
+$89,188 - the largest number in the file. Reality: a DOWNTOWN CONDO at
$250,000 for 921sqft, MLS 10230484, BHHS McLemore. Only 1 of 3 inputs was right.

### Other corrections from this pass
  2157 Wabash $28,000 -> $42,000, and bans hard money too
  4955 Amboy $90,000 -> $270,000 (exactly 3x)
  605 E Mallory SOLD 7/9/26 $38,000
  2236 Stovall listing dead since 2022 | 2316 Eldridge SOLD 12/16/22 $20,000
  2226 Eldridge SOLD 12/9/22 $26,000 | 2181 Brown SOLD 5/15/25 $50,000
  1011 Harrison SOLD 7/9/25 | 1049 S Willett is a DUPLEX not a house
  1339 Stonewall conflicts $21,350 off-market vs $40,000 live
  432 W Peebles SIXTEEN price drops $62,500 -> $42,000 in 6 weeks
Confirmed active adds: 766 Hastings, 341 E Mclemore (double lot), 817 S Parkway,
119 Dove, 80 E Bodley, 123 W Frank, 2157 Wabash, 3108 Beaumont, 2281 Alameda,
2481 Peres, 2331 Staten, 808 Columbia, 432 W Peebles, 2076 Farrington.

FINAL: 507 properties | TAKE 8 | THIN 15 | NEGOTIATE 20 | WATCH 9 | PASS 34 |
VERIFY 347 | DEAD 74 | confirmed active 86. 142 tests pass.

## T14 - Next block
- 347 unverified rows. This is the whole remaining job and it needs either
  per-address verification at scale or a licensed data feed.
- Highest-value unverified not yet checked: the 38108 and 38114 blocks.
- Still open: real transactional funding quote; 1571 Jackson Ave price;
  890 Craft Rd sqft (1,100 vs 2,999); confirm 3803 S Mendenhall is a house;
  confirm 432 W Peebles live price (42k vs 67k).

## T15 - DONE: BULK VERIFICATION THROUGH PUBLIC SYNDICATION

The user pushed back on the "licensed feed" framing and was right. Every row
already had a street address. What they lacked was a confirmed status.

### THE METHOD THAT WORKS
homes.com/memphis-tn/ZIP/under-100k/ loads with no login and returns 40 live
for-sale listings per page with address, price, square feet, beds, condition
remarks and the named listing agent. Footers state "Page 1 of N". This is bulk
verification on public syndication, exactly as the brief asked. The unfiltered
ZIP page is useless - it front-loads $99k-$211k portfolio product. The
under-100k view surfaces the actual buy box.

### ZIPs swept this pass: 38106, 38108, 38109, 38114, 38118, 38127
### RESULT
  20 previously unverified rows -> confirmed ACTIVE with a named agent
  5 new properties added from the pages
  2 new TAKEs
  confirmed active 86 -> 114
  527 properties | TAKE 10 | THIN 17 | NEGOTIATE 23 | WATCH 15 | PASS 49 |
  VERIFY 335 | DEAD 78

### THE TWO NEW TAKES
2481 Peres Ave 38108 $19,990 / 1,044sf - our file said $29,500. A $15,000 cut.
  Vacant, 4 bed, Redfin estimate $44,935, rent estimate $965. Spread +$18,164.
2426 Hunter Ave 38108 $5,500 / 910sf - burn out, sold as-is. The cheapest real
  house in the file. Spread +$12,823 even graded DISTRESSED.

### PRICE ERRORS THE PAGES CAUGHT
  1654 Ely St $95,000 -> $49,900 (half, and it was a live Section 8 rental $1,000/mo)
  3125 Sheffield Cv $95,000/1,183sf -> $90,000/891sf (ARV was 25 percent too high)
  4711 Dalton Rd $89,000 -> $79,000, tenanted at $1,000/mo
  3433 Beech Grove $79,900/1,000sf -> $74,900/1,260sf (bigger and cheaper)
  126 Lucy Ave 1,000sf -> the live listing is 126 Lucy at 1,511sf and $9,900

### BEST CONDITION FINDS
  1212 Merchant St $65,800 - roof, windows, electrical and plumbing all done
    6-8 years ago and working. No structural issues. Fair-condition tier.
  855 Hilton St $84,888 - new furnace 2023, AC condenser 2023, flooring 2023,
    roof 2022. Was leased to Section 8 at $1,250/mo.
  2204 Clayton Ave $50,000 - new plumbing, new electrical, new back roof and
    rafters, 6 month water heater.
  2681 Donna Ave $55,000 - new roof 2023, rent $800-900.

### BIGGEST DISCOVERY BEYOND THE MODEL
  2601 Jackson Ave 38108 $80,000 - one third acre corner lot WITH ZONING
    VARIANCE AND PLAN APPROVALS ALREADY IN PLACE FOR A FOUR-PLEX.
  4987 Appleville St - the seller also owns 396 W Holmes, 356 Delta, 3461
    Dagget, 693 Bonwood and 4897 Southaven. A SIX-PROPERTY SELLER.

### HARD BLOCKERS CONFIRMED THIS PASS
  794 Nonconnah Rd, 4987 Appleville St, 2877 Brewer Ave: explicit no-wholesale
    and no-assignment language. 2356 Dexter Ave and 2204 Clayton Ave too.
  600 E Mckellar Ave carries a 5 percent buyer premium on top of the bid.

### STILL UNVERIFIED: 335 rows, concentrated in 38111 (23), 38118 (45),
38106 (26), 38114 (38), 38127 (32). Same method, same URLs.

### OPEN LOOSE ENDS CARRIED FORWARD
  Real transactional funding quote; 1571 Jackson Ave price; 890 Craft Rd sqft
  (1,100 vs 2,999); confirm 3803 S Mendenhall is a house; 432 W Peebles live
  price (42k vs 67k).

## T16 - DONE: MULTI-SOURCE SYNDICATION. REDFIN IS THE BEST TOOL WE HAVE.

### WHICH SITES ACTUALLY LOAD
  HOMES.COM  loads. 40 listings per page, address/price/sqft/beds/agent/remarks.
    Footer states "Page 1 of N". The /under-100k/ view is the only useful one.
  REDFIN     loads AND IS THE BEST OF THE THREE. URL pattern:
    redfin.com/zipcode/ZIP/filter/max-price=100k
    Carries what the others do not: LISTING AGE IN DAYS, YEAR BUILT, bank-owned
    and auction flags, and sqft on a minority of cards. Roughly a fifth of the
    payload of Homes.com, so it sweeps faster.
    NOTE: /houses-under-100k does NOT apply the filter. Use /filter/max-price=100k.
  ZILLOW     loads and is the best single source for SQUARE FOOTAGE, but a ZIP
    page returns 269 chunks that are mostly map tiles. Too expensive to sweep
    at scale; use it for a targeted single address.

### RESULT
  confirmed active 114 -> 151. 559 properties, 558 graded.
  TAKE 10 | THIN 16 | NEGOTIATE 30 | WATCH 31 | PASS 64 | VERIFY 319 | DEAD 88

### THE BUG THIS RUN CAUGHT - BIGGEST OF THE WHOLE PROJECT
1732 Farrington St was our #1 TAKE at +$53,838, graded TURNKEY. It is a
FULL-GUT REHAB - the interior has been completely gutted. Redfin's listing text
says so plainly. It graded TURNKEY because the tier is inferred from `remarks`
and the remarks never mentioned the gut.
Corrected: +$53,838 -> +$15,078 at DISTRESSED. Still a TAKE, because the new
roof, siding and windows are done and you are buying a weather-tight shell for
$10,000 - but $38,760 of phantom profit is gone.

ROOT CAUSE AND FIX: tier was being guessed from free text. screener.py already
reads an explicit `tier` column, so 39 rows that were actually read on a live
page now carry an operator-established tier instead of an inference. Any row
where the listing text describes condition must get one.

### PRICE CORRECTIONS
  2157 Wabash    $42,000 -> $23,000, 155 DAYS ON MARKET, vacant, utilities off.
                 Blocks: no wholesalers, no assignments, no seller financing,
                 AND NO HARD MONEY LOANS.
  2455 Twain     $80,700 -> $65,000
  3076 Jean Dr   $107,000 -> $94,950
  3421 Piney Woods  FOR SALE BY OWNER, 308 DAYS ON MARKET, $75,000.

### BEST CONDITION FINDS
  4518 Whiteside St 38109 $85,000 - new roof, new windows, central HVAC 3 years
    old, recent exterior paint. Interior finishing only. Best fair-condition
    house in 38109.
  1972 Whitney Ave 38127 $85,000 - fully renovated, NEW HVAC, new vinyl, paint.
  2704 Fizer Rd 38114 $91,500 - renovated, new HVAC, new windows, LVT. Rents
    $1,200-1,400.
  1393 Michigan St 38106 $60,000 - updated inside and out.
  1772 Preston St 38106 $90,000 - recently rehabbed, new roof.

### CHEAPEST REAL HOUSES FOUND
  2351 Marble Ave 38108 $14,999 / 864sqft - vacant, NO MECHANICALS, full rehab.
    Cheapest house in the file. Grades THIN even at DISTRESSED.
  64 W Gage Ave 38109 $18,500 / 4bd on 0.29 acre - can expand to 4/2.
  1926 Riverside Blvd 38109 $35,000 / 4bd 2ba - complete renovation needed.
  1431 Gaither St 38106 $4,000 - FIRE DAMAGE, access unavailable for safety.
  106 Dover Ave 38106 $13,000 - structure may need DEMOLITION, priced for land.

### SENSITIVITY CHECK - KEEP THIS, IT SAVES FUTURE WORK
124 of the 326 unverified rows carried a placeholder sqft (56 sat at exactly
1,000, 26 at 900, 24 at 1,200). Every one was re-run at 1.6x and 2.0x the
placeholder. ZERO reached TAKE. The unverified mass is NOT hiding deals behind
bad square footage, so paying to chase sqft on dead rows is wasted money.

### SCOPE, STATED HONESTLY
317 rows unverified, but 88 are above $100k and were never callable. The real
in-box gap is 222 rows: 38108 (37), 38114 (31), 38127 (28), 38106 (25),
38111 (21), 38109 (13), 38126 (12), 38118 (11), 38116 (9), 38115 (7), plus tails.

### NEXT
Sweep the 222 in-box rows on Redfin (fastest), confirm each on Homes.com.
Then chase the multi-property sellers this run surfaced:
  Keller Williams 30-property package (Adam Watson) - 4110 Ward, 4082 Truman,
    4113 Print, 3417 Rockwood, 1373 Russwood
  Keller Williams 19-property Memphis portfolio (Christine Simonsen)
  Keller Williams $906,000 8-property package (Sondretta Green) - 3449 Henry,
    3206 Keystone
  Crye-Leike Tyler Tapley - 4987 Appleville + five more named addresses
  Crye-Leike William Haynes - 3471 Heckle and multiple others, bulk or single

## T17 - THE SITE SWEEP. REALTOR.COM WAS THE MISSING TOOL.

The user was right that T16 gave up too early. I named three sites and stopped.
This task went site by site. What actually loads:

| SITE | URL PATTERN | VERDICT |
| --- | --- | --- |
| REALTOR.COM | realtor.com/realestateandhomes-search/ZIP/type-single-family-home/price-na-100000/pg-N | THE BEST BULK TOOL. 24 per page, and SQUARE FOOTAGE IS ON EVERY CARD. Filters actually work. |
| TRULIA | trulia.com/TN/Memphis/ZIP | Works. Sqft on every card. But price/sort params are IGNORED, so it lists all 157 unfiltered. |
| REDFIN | redfin.com/zipcode/ZIP/filter/max-price=100k | Works. Best for DAYS ON MARKET, year built, auction flags. Fewer listings per ZIP. |
| ZILLOW | zillow.com/memphis-tn-ZIP/ | Loads but 269 chunks of map tiles. Per-address only. |
| HOMES.COM | homes.com/memphis-tn/ZIP/under-100k/ | Works. 40 per page. Agent names. |
| MOVOTO | movoto.com/memphis-tn/ZIP/ | BLOCKED - fetch fails |
| COLDWELLBANKER | coldwellbankerhomes.com | BLOCKED - fetch fails |
| CENTURY21 | century21.com/real-estate/... | 404 / redirects |
| ESTATELY | estately.com | BLOCKED |
| POINT2 | point2homes.com | BLOCKED |
| FORECLOSURE.COM | foreclosure.com/listings/... | ZIP URL falls through to the national homepage. Needs an auth session. |

### THE THREE FILTERS THAT MATTER ON REALTOR.COM
1. `/type-single-family-home` - WITHOUT THIS THE COUNT IS MEANINGLESS. 38108 shows
   "85 homes" unfiltered and "63" single family. The missing 22 are mostly RAW LAND
   at $5,000-$10,000 per lot from ONE land-bank seller (Crye-Leike, lots on Davis,
   Pope, Locust, Austin, Hubbard, Shasta and Dexter). Those lots are not deals we
   can wholesale as houses and they were inflating every count.
2. `/price-na-100000` - the only price filter that works across sites.
3. `/pg-N` - 24 listings per page. Real pagination, unlike Zillow.

### WHAT THE SWEEP FOUND
  38108: 63 single family under 100k, ALL captured. 33 new properties.
  38114: 41 single family under 100k, ALL captured. 14 new properties.
  Nearby-homes carousels bled real inventory in from 38109, 38111, 38118, 38106
  and 38127 - across the sweep, 4 more ZIPs got free coverage.

### RULE LEARNED: SQUARE FOOTAGE IS NOW THE DEFAULT, NOT A LUXURY
Realtor.com prints sqft on every single card. That kills the placeholder-sqft
problem that made 124 rows unmodellable in T15. From here, any row sourced from
Realtor.com carries a REAL size and the tier is the only open question.

### WHAT I STILL HAVE NOT DONE - STATED PLAINLY
215 in-box rows are still unverified, concentrated in 38108 (32), 38114 (29),
38127 (28), 38106 (25) and 38111 (21). The counts went down from 229 to 215, not
to zero. A single-family list of 63 in 38108 versus 32 still unverified in that
ZIP means the remaining rows are ones NO live source is currently listing - which
is itself the answer for many of them: if Realtor.com, Redfin, Trulia and
Homes.com all carry the same MLS feed and the property is not on any of them, the
listing is gone.

## T18 - THE TWO CEILING THAT ARE NOT ABOUT PRICE

Two questions decided every one of the 38127 rows, and neither of them was
"is the asking price low enough".

### 1. SIZE FACTOR ONLY PAYS SMALL
The model multiplies ARV by a size factor: 900 sqft or less gets 1.60, 1,100 gets
1.45, 1,300 gets 1.30, then it FALLS below 1.00 above 1,400 sqft (0.92 at 1,574,
0.78 at 2,354). That factor exists because small houses sell for more per foot.
But 38127's ARV band is only $70-$90/sqft - the lowest in the city. So in that ZIP:
  - a 2,354 sqft house at $95,000 nets ARV $128,867 and needs $70,620 of rehab
    at LIGHT. PASS, -$89,889.
  - a 1,684 sqft house at $70,000 nets $81,954 and needs $50,520. PASS, -$58,814.
  - a 1,574 sqft house at $49,000 needs $47,220 of rehab. That rehab is 96% of the
    asking price. PASS, -$39,450.
THE WORKING ZONE IS UNDER ABOUT 950 SQFT: cheap stock, a 1.6x size multiplier, and
a rehab bill of $27k instead of $70k. 61 active houses at 950sqft or under is
where every TAKE and almost every THIN in this file lives.

### 2. BIG LOTS ARE THE SUBTLEST OF THE CHEAP TRAPS
Every house that looked like a bargain on a per-foot basis in 38127 came with
0.27 to 0.69 of an acre attached. A quarter acre of Memphis side lot is worth
very little on its own and adds nothing to what a retail buyer pays for a 1,200
sqft house - but it does add to the tax bill and to the mowing. Do not let acreage
inflate a per-foot comparison.

### WHAT THE SWEEP PROVED
Realtor.com single family counts under 100k: 38108 63, 38114 41, 38127 146.
The 38127 number is the reason the file grew - 27 new properties from that one ZIP.
Confirmed active went 151 -> 215 across T17 and T18.
212 in-box rows still unverified. Still not claiming complete.

## T19 - THE CONDITION CLIFF. EVERY DEAL IN THIS FILE IS A BET ON UNREAD CONDITION.

This task finished the sweep across 38106, 38111, 38118, 38109, 38126 and 38108
remainder, and confirmed active went 215 -> 244. Then it did something more
useful than adding rows: it tested whether the TAKEs survive being wrong.

### THE TEST
Every TAKE was re-priced at three condition tiers: FAIR, DISTRESSED, SHELL.

RESULT: 0 OF 14 TAKES CLEAR AT SHELL. Not one.

  ADDRESS              ASK     SQFT  ASSUMED   AT FAIR   AT DISTR  AT SHELL
  57 W Frank Ave    29,500    1,147  TURNKEY   +16,695   -11,874   -29,016
  2849 Harvard Ave  38,700    1,016    LIGHT   +33,706    +8,699    -6,486
  953 Clack Pl      15,000    1,205    LIGHT   +28,788    -1,226   -15,058
  1732 Farrington   10,000      969 DISTRSSD   +34,959   +10,823    -3,659

ONLY 3 OF 14 SURVIVE AT DISTRESSED: 2849 Harvard, 1732 Farrington, 2426 Hunter.
The other 11 need FAIR OR BETTER.

### THE REAL PROBLEM IS THE TIER SOURCE, NOT THE MATH
9 of the 14 TAKEs carry the tier_reason "no condition language; assumed LIGHT".
The listing said nothing about condition, so the model assumed the middle. That
is the SAME failure as 1732 Farrington, just quieter - Farrington was caught
because its remarks said "gutted"; these say nothing at all, and silence was
read as LIGHT.

The ranked sheet now carries three new columns so this cannot hide again:
  TIER_SOURCE            OPERATOR (read on a live page) or INFERRED
  PROFIT_AT_DISTRESSED   the same deal if it needs more work than assumed
  PROFIT_AT_SHELL        the floor case
  CONDITION_RISK         CRITICAL / HIGH / MEDIUM / LOW

All 14 TAKEs land in CRITICAL (9) or HIGH (4) or MEDIUM (1). None are LOW.

### WHAT TO DO WITH THIS - THE HONEST OPERATING CONCLUSION
A TAKE in this file is NOT a deal. It is a NUMBER THAT SAYS "WALK THIS HOUSE".
The rows worth a drive, in order, are the ones that survive DISTRESSED:
  2849 Harvard Ave 38112 $38,700 - clears at DISTRESSED, still +$8,699
  1732 Farrington St 38109 $10,000 - already modelled DISTRESSED, +$10,823
  2426 Hunter Ave 38108 $5,500 - already modelled DISTRESSED, +$8,627
Everything else needs eyes on it before it is worth a bid.

### CLEANUP DONE THIS RUN
28 duplicate addresses were being carried in the raw file and the screener was
silently merging them. Deduped properly on the strongest row per address:
668 raw -> 640 unique. The file now has zero duplicate addresses.

### SIZE FLOOR, MEASURED
Across all graded active rows, TAKE/THIN by size:
  <=800 sqft     17 rows, median ask $58/sf, 4 good
  801-950        46 rows, $83/sf,          4 good
  951-1,100      66 rows, $72/sf,         11 good  <- best zone
  1,101-1,400    59 rows, $64/sf,          7 good
  1,401+         40 rows, $46/sf,          0 good  <- the 0.78 size factor kills every one
Above 1,400 sqft a house has to be nearly free. 40 rows, zero deals.

STATE: 649 properties, TAKE 14 | THIN 17 | NEGOTIATE 39 | WATCH 34 | PASS 140 |
VERIFY 301 | DEAD 104. Confirmed active 244. 206 in-box rows still unverified.
