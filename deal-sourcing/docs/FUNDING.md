# Double Close Funding Model

## What replaced the flat fee

The old model charged a flat $4,500 for a double close. That is wrong at both
ends of the Memphis price range:

| Purchase price | Real cost of funding + settling | Flat model |
|---|---|---|
| $10,000 | $3,518 | $4,500 (overstates by $982) |
| $29,500 | $3,706 | $4,500 (overstates by $794) |
| $38,700 | $4,259 | $4,500 (overstates by $241) |
| $90,000 | $5,901 | $4,500 (understates by $1,401) |
| $150,000 | $8,758 | $4,500 (understates by $4,258) |

On a $10,000 gut rehab like 1732 Farrington, the flat fee was hiding $982 of
real profit. On anything above $90,000 it was flattering the deal.

## How a double close is actually funded

Transactional funding is a short term loan that supplies the money for
settlement A (you buy from the seller) so that settlement A and settlement B
(your end buyer buys from you) can close back to back, usually same day. The
lender is in for hours, not months, which is why the fee is 1 to 2 percent
rather than a hard money rate.

## Line items modelled, in `atl_deals/funding.py`

| Item | Basis |
|---|---|
| Funding fee | 1.5% of the funded amount, $1,200 minimum |
| Title, leg A | Owner policy on the buy, short hold, bucketed by price |
| Title, leg B | Owner plus lender policy on the resale, 1.55x leg A |
| TN transfer tax | $0.37 per $100 of consideration, both legs |
| Settlement | $350 per closing, two closings |
| Recording | $25 per deed, two deeds |
| Wire | $35 per outbound wire, two wires |

## What it deliberately does not include

Rehab, holding costs, insurance, taxes, utilities, or the end buyer's closing
costs. Those belong to the deal, not to the funding.

## The honest limit

These are market-standard ranges, not quotes. A real lender quotes on the
specific file. Every number is a parameter in `FundingTerms`, so a real quote
replaces the modelled figure without touching any arithmetic.

`FundingTerms(quoted=True)` marks the figures as quoted rather than modelled.
Until then, every profit number in the sheet is an estimate and says so.

## The escape hatch that beats funding entirely

Some Memphis sellers offer owner financing. 1594 Maplewood St is listed at
$35,000 with 10% down, 2 points, 7.5% interest, interest only, 5 year balloon.
On a deal like that there is no transactional lender and no second closing to
fund, so the entire funding line item disappears. Where seller financing is on
the table it is strictly cheaper than a double close.
