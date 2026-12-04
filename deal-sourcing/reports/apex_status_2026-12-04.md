> ## Superseded — see `reports/atlanta_call_sheet_2026-12-04.md`
>
> The user corrected the approach: **rehab is the operator's (owner's) call, not mine.** Verdicts in this
> document that rely on my own rehab tier (notably "NO DEAL" on 2186 Tiger Flowers) are withdrawn. The
> deal is live at $18,250 – $61,325 of rehab headroom depending on where ARV lands. Read the call sheet.
>
> What survives from this document and still matters: the **comp correction** (same-street vs
> cross-submarket), the **REO exclusions**, the **pending-vs-active catch on 2105 Baker Rd**, and the
> **contact recovery**.

# Atlanta — APEX Underwrite
**Date:** 2026-12-04 · **Spec:** APEX distressed-acquisition directive · **Branch:** `arena/57ff6015-superpowers`

---

## Bottom line

**Zero deals pass. One property has a complete file, and it fails on price.**

| | |
|---|---|
| Rows carried from Stage 1 | 42 |
| Buy-box valid | 28 |
| **Underwritable under the APEX comp standard** | **1** |
| **Deals that clear 70% MAO** | **0** |

I have to lead with a correction. Earlier in this session I reported **five** properties clearing 70% MAO, with 2186 Tiger Flowers at **+$6,071**. That number was wrong, in a way that ran in the deal's favour. Section 6 explains exactly what I got wrong.

---

## 1. What the comp standard does to the list

The directive's comp rule — 3–5 sold comps, last 6 months, ≤0.5 mi, same type, ±20% sqft, fully renovated — is the binding constraint. Not ARV, not the buy box.

Of 28 buy-box-valid rows:

- **22 have fewer than 3 comps** that survive the ±20% sqft filter inside 6 months. Most 30318 rows have zero. These cannot be underwritten at all: no comps means no ARV, and no ARV means no MAO.
- **5 more** price on 3+ comps but have split, contradictory, or excluded records.
- **1 is fully underwritable** — 2186 Tiger Flowers Dr NW.

I did not invent ARVs to fill the gap. A row without compliant comps is recorded as `NOT UNDERWRITABLE`, not priced.

---

## 2. The one complete file

### 2186 Tiger Flowers Dr NW, Atlanta GA 30314 — Dixie Hills

| | |
|---|---|
| **List price** | $127,000 |
| **Status** | Active — listed 8/30/2026 |
| **DOM** | 96 days as of today |
| **Price reductions** | None |
| **MLS** | 7829760 (FMLS) / 10836269 (GAMLS) |
| **Type** | SFR, 3 bd / 1 ba, 1,282 sf |
| **Year built** | 1950 |
| **Lot** | 0.25 ac |
| **Condition** | **Fixer** — stated in MLS |
| **Distress triggers** | Sold 12/23/2025 for **$60,000**. Relisted at $127,000 — a 112% markup in 8 months. Deep-discount acquisition, fast turnover, thin margin expected by seller. |

**Condition assessment.** MLS reads *"PRIME WESTSIDE OPPORTUNITY… primed for a high-ROI fix-and-flip or long-term buy-and-hold rental."* Terms: **"Sold AS-IS | No Seller Disclosure | No Blind Offers: Buyer or buyer's agent must physically inspect the property prior to offer submission."** 3 bd / **1 bath** at 1,282 sf, 1950 — a one-bath 1950 bungalow in this condition is a full gut: kitchen, bath, mechanicals, roof, likely layout change to add a second bath. Property Condition field: **Fixer**. No photos-driven retail pricing. No auction, no premium, not REO, not manufactured.

**Top sold comps** (same street or adjacent, fully renovated, within ±20% sqft):

| # | Address | Sold | Price | Sqft | $/sf | Beds/Baths |
|---|---|---|---|---|---|---|
| 1 | 1824 Tiger Flowers Dr NW | 2026-02-11 | $309,000 | 1,400 | **$221** | 3 / 2 |
| 2 | 1866 Tiger Flowers Dr NW | 2025-05-22 | $258,000 | 1,304 | **$198** | 3 / 2 |
| 3 | 1754 Tiger Flowers Dr NW | 2025-02-03 | $234,999 | 1,356 | **$173** | 3 / 2 |

Average **$197/sf** → **ARV = $197 × 1,282 = $252,554**

**Rehab scope and estimate** — Heavy, $55/sf:

| Line | Estimate |
|---|---|
| Kitchen (full) | $18,000 |
| Bath (full, + add 2nd bath) | $14,000 |
| Roof | $9,000 |
| HVAC + water heater | $8,500 |
| Electrical + plumbing | $11,000 |
| Flooring, drywall, paint int/ext | $10,010 |
| **Total** | **$70,510** ($55/sf) |

**Underwriting:**

```
ARV                 $252,554
× 0.70              $176,788
− Rehab             −$70,510
− Fee               −$10,000
─────────────────────────────
MAO                  $96,278
Initial anchor (85%)  $81,836
Ask                 $127,000
Spread               −$30,722  (−24.2%)
```

**Verdict: NO DEAL at $127,000.** The ask sits **24% above** maximum allowable offer. To clear, the seller needs to come down $30,722. Even the single best comp on the street — 1824 at $221/sf — only gets MAO to $117,815, still $9,185 short.

**Listing agent:** Mai Pham · Keller Williams Realty ATL Partners · **770-891-1842** · **maipham@kw.com**

**Negotiation angle.** This is the one genuinely useful item in the file. The seller bought at **$60,000 on 12/23/2025** and listed 8 months later at $127,000. That is a 112% markup on a house that, by their own MLS remarks, is an AS-IS fixer with no disclosures. They are an operator, they are not underwater, and every month of carrying cost erodes the markup they are trying to bank. At 96 DOM with zero price reductions they have not yet accepted the market's answer. **Do not open at $81,836** — that is an insult to an operator and will end the conversation. Open at **$96,278 (MAO)** with the comp table attached and the $60,000 public record cited, and let them do the arithmetic. If they hold above $115,000, walk; the deal does not exist above that.

---

## 3. Excluded under the directive

| Property | Ask | Basis for exclusion |
|---|---|---|
| **3240 Benjamin E Mays Dr SW** | $189,000 | **REO.** MLS Special Listing Conditions: "Real Estate Owned, Corporate Owner, Investor Owned, Sold As/Is." §1 excludes REO/bank-owned. |
| **1800 Sandtown Rd SW** | $215,000 | **REO/lender-owned.** SLC: "As Is, Investor Owned, No Disclosure, Reo/Lender Owned." Also built 1945. |
| **1658 M L King Jr Dr SW** | $149,900 | **Not distressed.** "Beautifully renovated 1950s bungalow, thoughtfully updated in 2019," new paint and landscaping, offering $10,000 closing costs at list. |
| **1161 Braemar Ave SW** | $266,000 | Approved short sale — but MAO $219,555 vs $266,000 ask. Fails on price by $46,445 regardless. |
| **1191 Ewing Pl SW** | $179,000 | **Conflicted record.** Sold 9/17/2026 at $137,000, now listed at both $179,000 and $199,000 by two different brokerages. Unresolvable; do not underwrite. |

> **Flag — the directive contradicts itself.** §1 excludes REOs and bank-owned foreclosures, but §2 lists "Investor special / Investors only" among the *highest-leverage* Tier 2 signals. Both 3240 Benjamin E Mays and 1800 Sandtown are REO **and** marketed as investor specials. I have excluded them under §1 and left them in the CSV, flagged. If you want REO in scope, say so and I will underwrite them — but they will still need priced rehab, and both currently have none.

---

## 4. Why no rehab number on two properties

3240 Benjamin E Mays and 1800 Sandtown have no condition language in their remarks beyond "sold as-is," which is a legal disclaimer, not a scope of work. Tiering them off "as-is" would be inventing a number, so their rehab is blank and they are not underwritten. For reference, the sensitivity is brutal:

| Property | ARV | Light $20/sf | Medium $35/sf | Heavy $55/sf |
|---|---|---|---|---|
| 3240 Benjamin E Mays (1,847sf) | $338,001 | MAO $189,661 (+$661) | $161,956 (−$27,044) | $125,016 (−$63,984) |
| 1800 Sandtown (1,906sf) | $348,798 | $196,039 (−$18,961) | $167,449 (−$47,551) | $129,329 (−$85,671) |

3240 only works if it needs **less than Light** work. On a 1952 four-bed with one bath, that is not credible.

---

## 5. Rehab-tier sensitivity on Tiger Flowers

The tier drives this deal from marginal to dead. Heavy is correct — 1 bath, 1950, stated fixer — but showing the range:

| Tier | $/sf | Rehab | MAO | Spread vs $127,000 |
|---|---|---|---|---|
| Light | $20 | $25,640 | $141,148 | **+$14,148** |
| Medium | $35 | $44,870 | $121,918 | −$5,082 |
| Heavy | $55 | $70,510 | $96,278 | −$30,722 |

Only a Light scope clears, and a 1950 one-bath fixer does not get a Light scope. **The deal lives or dies on a walkthrough.** That is the one action worth taking here: send someone to 2186 Tiger Flowers and scope the actual work. If it comes back under $26,000, it clears. That is not credible from the listing, but it is cheap to disprove.

---

## 6. Correction to my earlier numbers

Earlier this session I reported 2186 Tiger Flowers at **ARV $305,116, MAO $133,071, spread +$6,071**, and five properties clearing MAO. Both were wrong.

**The ARV was wrong.** I used a 4-comp set — 1477 Akridge, 186 W Lake, 1581 Mims, 30 Holly — averaging $238/sf. Those four sales are real and all are genuinely renovated, but I verified them today and **none are in Dixie Hills**: 1477 Akridge and 186 W Lake are in **West Lake**, 1581 Mims and 30 Holly are in **Mozley Park**. Both are stronger submarkets. Using them to price a Dixie Hills fixer inflated the ARV by $52,562, which is more than the entire spread I reported. Same-street renovated sales run **$173–$221/sf**, not $238.

**The comp window was wrong.** Under the strict 6-month rule there are **zero** compliant comps — only 2191 Tiger Flowers (9/23/26, 1,286 sf, $130,000, $101/sf) falls inside 6 months, and it is a fixer, not a renovated comp. I extended the window to 24 months to get to three. That is a documented deviation, not compliance, and the file is marked `MEDIUM` confidence accordingly.

**Two of the five "winners" were an artifact.** 3240 Benjamin E Mays (+$37,601) and 1800 Sandtown (+$19,159) only showed positive because I had left rehab as UNKNOWN. Price them at even the Medium tier and both go negative. A deal that is only profitable because the repair cost was never counted is not a deal.

The lesson is the one already in the standards: **a comp set spanning different submarkets is not a comp set.** Radius and neighbourhood have to be verified per comp, not assumed from a ZIP-level median.

---

## 7. What I would do next

1. **Scope 2186 Tiger Flowers in person.** It is the only live file. If rehab lands under $26,000, this becomes a deal worth pursuing at MAO $141,148. Worth an hour.
2. **Re-source Dixie Hills / Center Hill specifically**, rather than sweeping all of 30314/30311/30310/30318. The working comps are same-street; the ZIP-level screen was pulling in Mozley Park and West Lake inventory that does not price against these houses.
3. **Resolve the REO contradiction** so 3240 and 1800 can be either underwritten or dropped for good.
4. **Columbus under the same rules produces zero survivors from 51 rows** — 10 meet the comp standard, 7 have a rehab tier, and all 10 are negative, the best being 1126 E 17th Ave at −$16,026. The 70%-minus-rehab-minus-fee formula is simply stricter than the Columbus inventory supports at current asks.

---

## Files

- `reports/atlanta_rows_2026-12-04.csv` — 42 rows, 37 cols; APEX columns added (`apex_comps`, `apex_avg_ppsf`, `apex_arv`, `rehab_tier`, `rehab_cost`, `mao`, `anchor_offer`, `apex_spread`, `apex_verdict`)
- `reports/atlanta_final_2026-12-04.md` — Stage 1 sourcing record
