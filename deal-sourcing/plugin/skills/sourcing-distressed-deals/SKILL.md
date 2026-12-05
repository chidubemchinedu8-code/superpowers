---
name: sourcing-distressed-deals
description: Use when sourcing, screening, ranking, or underwriting on-market real estate deals — especially wholesale, fix-and-flip, or buy-box acquisition work (Atlanta, MLS/RESO feeds, CSV exports, ARV, MAO, distress signals, seller/agent contact)
---

# Sourcing Distressed Deals

You are running a deal-sourcing pipeline, not a brainstorm. The seller's
motivation is a hypothesis until the remarks, price history, and days on market
agree. The ARV is a hypothesis until comps support it. Treat every listing as
guilty of being a bad deal until the spread proves otherwise.

## The Rule

Never present a property as a deal without all four:

1. **It clears the buy box** — every criterion, with the failing rule named if not.
2. **The ARV rests on comps** — same type, same area, recent, and the count stated.
3. **The math survives 70% MAO** — repairs and fee subtracted, spread shown.
4. **Someone can actually be reached** — agent or seller contact present and
   not on a do-not-contact list.

If any of the four is missing, the property goes to **Review**, not Deals. A
hot lead you cannot make money on is not a deal.

## Workflow

1. **Read the engine's outputs before touching a property.**
   `out/deals.csv`, `out/review.csv`, `out/rejected.csv`. Rejected rows carry the
   exact rule that failed. Never re-litigate a rejection without new data.
2. **Work Deals top-down.** Rank is grade, then spread, then distress, then comp
   confidence. A-grade with 100 distress is a phone call; D-grade is a spreadsheet
   exercise.
3. **For each deal, state the story in one line:** why the seller is motivated
   (cite the remark or the price cut), what the ARV rests on (how many comps, how
   far, how recent), and what MAO means for the offer.
4. **Pull the comps** (`out/comps.csv` or the Comps tab) before any offer.
   If a comp is a different condition band — gutted, fully renovated — say so and
   adjust the ARV by hand, then re-underwrite with `buybox.underwrite()`.
5. **Scrub contact before dialing.** `data/dnc.csv` and `data/consent.csv` gate
   every contact. A `cold` consent label means scrub against your calling
   platform first. Never claim consent the ledger does not show.
6. **Log the outcome.** Called, no answer, appointment, offer, dead — the next run
   should not re-surface a dead lead.

## Buy Box: IBUYHOMES Acquisition Criteria

- 3+ beds standard. 2 beds only if ARV ≥ $85,000, sqft ≥ 900, and ≥ 3 two-bed
  comps within 1 mile. No 1-bed, no exceptions.
- No manufactured, modular, or mobile. Condo/townhome only with recent direct
  comps inside the building/complex.
- Max 4,000 sqft. ARV $75,000–$500,000. Year built 1950+ (older = case-by-case).
- Must have a reachable listing agent or seller contact.

## Underwriting

```
repairs = sqft × condition $/sqft     light 22 · moderate 35 · heavy 50
MAO     = 0.70 × ARV − repairs − $10,000 fee
spread  = MAO − list price
grade    A ≥15% · B ≥8% · C ≥0% · D <0%
```

Grade D never goes in Deals. It goes in Review as "meets the box, no spread".

## Data Discipline

- Only feed-based data. No portal scraping, no bypassing authentication, no
  harvested contact lists. If a source's terms forbid it, the source is out;
  say so instead of routing around it.
- Dedupe by normalized address + city; keep the copy with a reachable contact.
- Every number in the sheet must be reproducible from `config/buybox.atlanta.json`
  and the comps tab. If you cannot reproduce it, you cannot defend it.

## Red Flags

| Thought | Reality |
|---|---|
| "It's cheap, it must be a deal" | Cheap is usually repairs. Run the MAO. |
| "The ARV is obviously higher" | Then show the comps, or move it to Review. |
| "I'll just find the owner's cell" | That is skip tracing without consent. Stop. |
| "One comp is enough" | One comp is a guess. Three in radius is a number. |
| "The seller seems motivated" | Motivation is remarks + price cuts + DOM, not vibes. |
| "The sheet says pass, ship it" | Read `Why Flagged`. Pass still needs a spread. |

## Deliverable

A ranked Sheet tab where each row can be defended on one screen: address,
contact, price, ARV and its basis, MAO, spread, distress, and the reason.
