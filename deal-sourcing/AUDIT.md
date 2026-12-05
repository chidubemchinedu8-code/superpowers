# Operating System Audit

**Date:** 2026-12-04
**Scope:** the live wholesaling operation (Drive + Google Sheets) and `deal-sourcing/` in this repo.
**Method:** read the actual artifacts and ran the actual numbers. Nothing below is inferred from marketing copy.

Every clause is marked:

- **[BUILT]** exists and was executed
- **[PARTIAL]** exists, works, but has a specific gap
- **[MISSING]** does not exist
- **[BROKEN]** exists and produces a wrong or unreliable result

---

## 0. What actually exists

| Layer | Where | Verdict |
|---|---|---|
| Sourcing engine (ingest → distress → comps → buy box → underwriting → compliance → publish) | `deal-sourcing/atl_deals/` | **[BUILT]** 37 tests pass |
| Underwriting maths (MAO, spread, grade) | `atl_deals/buybox.py` | **[BUILT]** |
| ARV from sold comps | `atl_deals/comps.py` | **[PARTIAL]** – see B1 |
| Comp producer / discovery | — | **[MISSING]** |
| Buyer database | Drive: 3 market spreadsheets | **[PARTIAL]** – no buy boxes, no verified deeds |
| Buyer identification research | Drive: 13-column schema | **[BUILT]** as a manual prompt |
| Buyer ↔ deal matching | — | **[MISSING]** |
| Rental-buyer channel | — | **[MISSING]** |
| QC stage before the lead list | — | **[MISSING]** |
| Deal package generation | Drive: Buyer Brief / Buyer Summary docs | **[BUILT]** manual, inconsistent |
| RealVenture 5-sold-comp rule | `config/buybox.atlanta.json` | **[BROKEN]** – rule not enforced |
| RealVenture screening in general | `buybox.py` + `comps.py` | **[PARTIAL]** |

**Headline:** the engine is real and tested. The **buyer side is the weak half**, and it is the half that decides whether a deal is worth sourcing at all.

---

## 1. What we've built

**[BUILT]** A deterministic sourcing pipeline, Atlanta-first, standard-library only:

```
ingest → distress score → sold-comp ARV → buy-box rules → MAO/spread/grade
      → DNC/consent compliance → Google Sheet + CSV archive
```

**[BUILT]** Every property receives exactly one of **PASS / REVIEW / REJECT**. There is no unlabelled row and no silent drop.

**[BUILT]** Deterministic code for the things that must never drift: coordinate normalisation, dedupe, comp selection, MAO, distress scoring, validation.

**[BUILT]** Six-tab Sheet: Deals, Review, Rejected, Comps, Buy Box, Run Log.

**[BUILT]** The buyer-research methodology already in Drive — and it is genuinely good:

```
Market | Entity or Business Name | Role | Local Evidence | Recent Acquisition Evidence
| Published Email | Phone | Contact Page | Website | Contact Source URL
| Acquisition Source URL | Directly Takes Title? | Assignment/JV Acceptance Evidence
| What Still Needs Verification
```

**[BUILT]** Manual deal-packaging: `Buyer Brief` and `Buyer Summary` docs, both carrying honest disclaimers ("preliminary… not an appraisal… verify independently").

**[BUILT]** Live deals in progress on three properties — which is more operating reality than most wholesalers have.

---

## 2. What works

**[BUILT] Determinism at volume.** 200+ candidates per run is a throughput problem, not a judgement problem. The pipeline is already deterministic; the constraint is the comp feed, not the filtering.

**[BUILT] Hard-fail discipline.** Manufactured/modular banned, 1-bed never allowed, low-confidence ARV blocked from Deals, GRADE D never reaches Deals. These are absolute and tested.

**[BUILT] Honest underwriting posture.** Repair bands by condition, conservative ARV factor, explicit "sqft missing → MAO optimistic" note.

**[BUILT] Evidence discipline in buyer research.** Every row says *what still needs verification*, and *no* row claims a verified deed. That is the correct default.

**[BUILT] Compliance gate.** DNC + consent checked before a contact is published.

---

## 3. What's broken or unreliable

### B1 — Comp standard is now flexible by neighbourhood **[RESOLVED 2026-12-04]**

> **Fixed.** The comp requirement now flexes with market depth: **5** qualifying
> comps in a liquid market (8+ sold in radius), **3** where the market is thin.
> High confidence still needs 5. The `ARV Method` column states which standard
> applied. Original finding preserved below.

### B1 (original) — a flat 5-comp rule was not enforced **[BROKEN]**

`comps.py` sets `high` at 5+ comps, `medium` at `min_comps` (3) with CV ≤ 30%, else `low`. `buybox.py` only blocks `low`.

**Consequence:** a 3-comp ARV with tight variance is graded `medium` and **flows into Deals**. A deal underwritten on 3 comps is being presented with the same authority as one underwritten on 5+.

**Evidence from your live deals:**

| Deal | Sold comps supplied | Verdict under RealVenture |
|---|---|---|
| 1527 E Hudson St, Columbus | 5 | passes the 5-comp rule |
| 45 E Parkwood Dr, Dayton | 3 | **fails** – only 3 eligible sold comps |
| Atlanta 30318 (Summary) | 0 | cannot be underwritten at all |
| Atlanta 30318 (JV) | 0 | cannot be underwritten at all |

The README currently advertises "3+ qualifying comps." That row contradicts RealVenture's 5-comp standard. **Needs your decision** (see §9, P0-a).

### B2 — The existing calculator and the engine disagree on the same deal **[BROKEN]**

Same property, 2314 Henrianne Ct, Cincinnati OH 45225, ARV $175,000, purchase $105,000:

| Source | Result |
|---|---|
| RealEstateSkills calculator | **Net profit $48,700 · ROI 41.43%** |
| Our engine (70% ARV − repairs − fee) | **Spread $6,000 · 5.7% → REVIEW** |

They are not contradicting each other — they are computing **different quantities**. The calculator computes realised net profit after sales costs. The engine computes the spread between asking price and maximum allowable offer, as a percentage of asking price.

**Consequence:** you have two cash-flow tools giving opposite go/no-go signals on the same house, and no written definition of which number means "this is a deal." This is the single most dangerous inconsistency in the system, because it is invisible.

### B3 — Repair modelling removed from underwriting **[RESOLVED 2026-12-04]**

> **Fixed by removal, per operator decision.** Repairs are yours to set before an
> offer. MAO is now `0.70 x ARV - fee`, with no repair term, so no modelled figure
> can silently contradict your inspection. The Sheet carries `Max Offer (MAO)`,
> `Open Offer (65%)` and `Offer % of Ask` instead of `Condition` / `Repairs Est`.
> Original finding preserved below — it remains the correct analysis of why the
> automated repair figure was unsafe.

### B3 (original) — Repair costs were invented from sqft **[BROKEN]

`Listing` has **no repair field**. Repairs = `sqft × psf band`, where the band comes from distress score. Your own briefs contain explicit seller-reported repair figures ($7,000; $5,000; up to $38,000) that the engine **cannot ingest and never sees**.

**Evidence — same four live deals, both methods:**

| Deal | Seller-reported repairs | Engine repairs (light band $22/sqft) | Grade if seller figure used | Grade if engine estimate used |
|---|---|---|---|---|
| 1527 E Hudson St | $7,000 | $27,100 | **A** (24.0%) | **C** (5.7%) |
| 45 E Parkwood Dr | $5,000 | $21,500 | **A** (53.0%) | **C** (6.9%) |
| Atlanta 30318 (Summary) | $38,000 | $23,100 | **D** (−15.0%) | **D** (−4.8%) |
| Atlanta 30318 (JV) | $40,000 | $23,100 | **D** (−18.6%) | **D** (−7.0%) |

**Two deals flip from A to C** depending purely on which repair number you believe.

Neither answer is obviously right: the engine **over-estimates** repairs on light-rehab houses (assumes $22/sqft on a house needing $5k), and the seller **under-states** them on heavy ones. The defect is not the estimate — it is that the system has no concept of *whose* repair number it is using, so a seller's optimistic claim and a conservative model produce the same-looking grade.

### B4 — Buyer research has no buy boxes at all **[BROKEN as a buy-box database]**

All three market sheets use the same 13 columns. None of them contain a single field for price band, bed/bath floor, condition tolerance, strategy (flip/rental/land), close speed, POF, or proof of funds.

- **50 rows** across Akron + Columbus
- **0 rows** state a buy box
- **0 rows** state a verified recent acquisition

Every row says: *"No independently verified recent county deed or closing reviewed."*

**Consequence:** this is a **contact list with evidence quality ratings**, not a buy-box database. You cannot match a deal to a buyer with it, because it does not record what any buyer wants to buy.

### B5 — Cross-market duplication inflates the pipeline **[BROKEN]**

Akron sheet: 25 rows. Columbus sheet: 25 rows. **9 entities appear in both** — BiggerEquity, Buy Box Cartel, DispoBridge, Homesmith, MREI, Ohio Cash Buyers, Priority Home Buyers, Sesa Properties, Wholesale With Alex.

50 rows collapse to **41 distinct entities**, and 8 of those 9 are *national or network* operators appearing identically in every market — meaning the true local-buyer count is lower still.

**Consequence:** pipeline numbers overstate real coverage by ~18%, and the same "national dispo network" is counted as a separate buyer in each market.

### B6 — Dedupe ignores ZIP **[PARTIAL]**

`pipeline.dedupe()` keys on `(address, city)`. The same street name in two ZIPs within one city collapses into one record, silently dropping a real property.

---

## 4. What's missing

**[MISSING] Comp production.** The engine consumes comps; nothing produces them. Every ARV depends on a file somebody assembles by hand. This is why your Atlanta deals have zero comps.

**[MISSING] Buyer ↔ deal matching.** No code answers "which of my buyers would take this house, and at what price."

**[MISSING] Rental-buyer channel.** No rent estimates, no cap rate, no cash-on-cash, no DSCR anywhere in the codebase. Your Discord list includes explicit rental buyers (≥8% cap, 20%+ CoC, Section 8, BRRRR) and the system cannot evaluate a single one of their criteria.

**[MISSING] QC stage.** No independent check between underwriting and the lead list. The only thing standing between a bad ARV and your buyer list is your attention.

**[MISSING] Stale-data clock.** Nothing forces re-verification of a buyer contact or a buy box after N days. A 6-month-old "$25k–$200k, any condition" box will still be presented as live.

**[MISSING] Automated brief generation.** The three deal docs are hand-written and already inconsistent with each other (ARV $245,000 vs $240,000; repairs $38,000 vs $40,000; "medium rehab" vs "medium-to-heavy, not cosmetic" for the same property).

---

## 5. How the existing buyer-identification prompt fits

It should be **kept and extended, not replaced.** It already does the hard part correctly: it labels every claim with its evidence source and refuses to assert a verified purchase it has not seen.

**Keep as-is (do not touch):** the 13-column schema, the `Directly Takes Title?` distinction, and the mandatory `What Still Needs Verification` column.

**Extend, by adding columns — not by rewriting rows:**

| New column | Why |
|---|---|
| Buy box (price min/max) | without it, no matching is possible |
| Bed/bath floor | separates 2-bed-tolerators from 3-bed-only |
| Condition tolerance | cosmetic-only vs gut vs brick-only |
| Strategy | flip / rental / land / BRRRR / Section 8 |
| Close speed commitment | 7 days vs 45 days |
| POF / EMD stance | whether they can actually perform |
| Zip allow-list / exclusion list | e.g. 44107/44134 only; no Paterson/Passaic |
| Market scope | local vs national-network (fixes B5) |
| Verification date + next re-verification due | fixes the stale-data gap |

**One rule to add, and it matters:** a row is a **lead**, not a buyer, until a human has had a conversation and recorded it. The schema should carry `contact_status` = `researched / contacted / qualified / closed_with`. Two of your Discord contacts have "closed with this buyer before" — those two are worth more than the other forty combined, and the system currently cannot tell them apart.

---

## 6. How to incorporate the full buy-box database

Do **not** merge the sources. Keep them as four separate, separately-versioned tables, because they answer four different questions and one of them is not yours to change:

| Table | Contents | Owner |
|---|---|---|
| `buyers.csv` | one row per buyer/entity, with buy box + verification state | you |
| `market_demand.json` | per-market demand: which zips, which types, how deep | you |
| `realventure_rules.json` | 5 sold comps, sold-vs-active separation, conservative ARV, repair confidence | **RealVenture — read-only** |
| `buybox.atlanta.json` | our own acquisition box | us |

**Do not merge different buyers into one universal box.** That is the failure mode you already flagged, and it destroys the only thing that makes a buyer list valuable: specificity.

**What is shared is computed, never hand-written.** Derive two things from the four tables:

1. **Shared criteria** — criteria common to ≥2 buyers (e.g. "no HOA", "no septic"), labelled with which buyers share it.
2. **Coverage map** — for each market/zip/type/price band, *how many* buyers are actually active.

That second one is the output that should drive sourcing. Right now sourcing is driven by our own acquisition box. It should be driven by **where buyers demonstrably are** — a deal that passes our box but has zero registered buyers is a hobby, not a business.

**Provenance is not optional.** Your Discord list is third-party marketing copy: 45 posts, ~30 handles, ~40 boxes, **2** with any evidence of a completed purchase. It must be stored as `source=discord_post`, `evidence=unverified`, and be *incapable* of outranking a buyer you have actually transacted with.

**It also conflicts with your Atlanta box.** Many GA buyers on that list take 2-bed, any condition, pre-1950, ARV > $500k — which your current Atlanta config excludes. That conflict is information, not noise: it says the Atlanta box is narrower than the Atlanta market.

---

## 7. How to build the rental-buyer channel

This is a **second underwriting path**, not a new agent. It shares ingest, dedupe, comps, and compliance, and differs only after ARV:

```
ARV → rent estimate → NOI → cap rate → cash-on-cash → DSCR → rental verdict
```

**What each rental buyer actually needs decided:**

| Criterion | Test |
|---|---|
| Cap rate ≥ 8% | `NOI / all-in` |
| CoC ≥ 20% | `annual cash flow / cash invested` |
| Section 8 | rent comps from the Housing Authority payment standard, not market rent |
| BRRRR | `ARV × 0.75 − all-in ≥ 0` (refinance-out test) |

**Non-negotiables:**
- **Rent is a comp, not a guess.** Same discipline as ARV: 3+ verified rent comps within radius, or the rental verdict is `REVIEW`.
- **Never invent rent.** If no rent comps exist, the property is `REVIEW — rental unproven`, full stop.
- **Land is a third path**, not a rental: acreage, zoning, utility access, access easement.
- **Property type decides the path.** A 2-bed in Cleveland is a rental; a 4-bed in Columbus is a flip. Sourcing should carry both verdicts and let buyer depth pick.

---

## 8. Are multiple specialised agents technically feasible?

**Yes — but you need one, not three.**

Three agents (Discovery / Underwriting+Match / QC) would be technically straightforward: the pipeline stages are already cleanly separable and unit-testable. But two of the three would be **wrappers around deterministic code that already exists**, and an agent wrapping deterministic code adds cost and a failure mode without adding judgement.

| Proposed agent | Verdict | Why |
|---|---|---|
| Discovery | **Do not build as an agent.** | This is a data-acquisition problem (MLS/RESO, county records, list sources). An agent does not solve a missing feed. |
| Underwriting + Match | **Build.** | Genuine judgement: decode messy remarks, choose repair band, decide comp eligibility, pick which buyer fits. |
| QC | **Build, as a second pass — and it is the one that pays.** | It is the only thing that can catch B1–B5, because it checks work it did not produce. |

**The QC stage must be an adversary, not a proofreader.** It should re-derive the ARV from raw comps without seeing the first pass's answer, then compare. If the two ARVs disagree by more than ~10%, the property goes to REVIEW regardless of how good it looks.

**Sequencing matters:** QC is worth nothing until comps are real (B1) and repairs are honest (B3). Build those first, then the agents have something truthful to check.

---

## 9. Prioritised implementation plan

### P0 — Stop the bleeding (this week, no new infrastructure)

**P0-a. Flexible comp standard. [DONE]**
5 comps in a liquid market, 3 where the market is thin. High confidence still requires 5. Configured under `liquidity` in `config/buybox.atlanta.json`.

**P0-b. Define ONE number that means "deal." [DONE]**
`spread = MAO − asking` is the screening number; realised net profit is the post-sale number. They are never compared. Documented in README and the Run Log tab.

> **New consequence to watch:** with no repair deduction, screening passes rose
> from 8 to 17 on the sample. Those are asking-price screens, not approvals. Your
> repair budget is the filter that turns them into offers.

**P0-c. Remove repairs from the automated math. [DONE]**
Repairs are the operator's judgement call, set before any offer. MAO is now `0.70 x ARV - fee`. Added a 65%-of-asking opening offer as the negotiating anchor, with a flag when that anchor already exceeds MAO.

**P0-d. Fix dedupe to include ZIP.** One-line key change; prevents silently dropping properties.

**P0-e. Add `market_scope` + `contact_status` to the buyer schema, and re-dedupe the 3 sheets.**
41 distinct entities, not 50. Two qualified buyers, not forty.

### P1 — Make the buyer side real (next 2 weeks)

**P1-a. Add the 9 buy-box columns to the research schema (§5).** Extend, never rewrite.
**P1-b. Ingest the Discord list as `evidence=unverified`, one row per buyer, never merged.** Keep the two "closed before" buyers in a separate `qualified` tier.
**P1-c. Build the coverage map (§6) and make it drive sourcing.** Sourcing follows buyer depth.
**P1-d. Comp production.** Without this, every ARV downstream stays a guess. Highest-leverage missing piece in the system.

### P2 — Close the loop (weeks 3–4)

**P2-a. Buyer ↔ deal matching.** Given a REVIEW/PASS property, output ranked buyers with the reason each fits.
**P2-b. Automated brief generation** from the same data that produced the grade. Ends the $245k/$240k and $38k/$40k contradictions.
**P2-c. Stale-data clock** — buy box and contact re-verification dates enforced.
**P2-d. Rental + land underwriting paths (§7).**

### P3 — Only after P0–P2 are honest

**P3-a. Underwriting+Match agent.**
**P3-b. Adversarial QC agent** with independent ARV re-derivation.
**P3-c. Discovery** — only once you have a legitimate data feed to discover *from*.

---

## What I am not claiming

- I have not run your Discord list through any verification. It is unverified marketing copy.
- I have not changed the 5-comp rule, the repair model, or any verdict — those need your approval first.
- The "what works" items are tested (37 tests). The buyer-side items are read, not tested, because no code consumes them yet.

---

## The one-line version

**Your sourcing engine is stronger than your buyer data, and your buyer data is the thing that decides whether a sourced deal is worth anything.** The urgent work is not more agents — it is (1) making the 5-comp rule real, (2) making repair costs honest, and (3) turning 50 contact rows into 41 scored buyers with actual buy boxes.

---

## 10. Update — the existing system was found (2026-12-04)

The earlier audit said the prior sourcing prompt and buy-box work were **not
available**. That was wrong: they live in
`github.com/chidubemchinedu8-code/wholesale-realestate`, cloned and read.

**What is actually there — and it is substantial:**

| Asset | Content |
|---|---|
| `SKILL.md` | 6-stage workflow: deal finder → qualify → analyze → comps → offer → find buyer → close |
| `distressed_property_leads_underwriting_tracker.csv` | **96 Cleveland leads**, 28 columns, fully documented |
| `underwriting/` | **20 ARV batch files** of sold-comp screens |
| `dossiers/` | **35+ per-property dossiers** |
| `*_buyer_research.tsv` | **36 markets × 25 rows** |
| `deliverables/` | Cleveland screening, holds, exclusions, action queue |

**This is better raw material than the new engine.** It records ARV ranges with
explicit confidence, lists rejected comps *with the reason each was rejected*,
and refuses to give a final ARV when the comp set is not compliant. That
discipline is the thing to preserve.

**Its standards were never written down in one place**, which is why they drifted:

| Value | Repo said | Drive said | Engine said |
|---|---|---|---|
| Comps | 3–5 renovated, 6 mo | — | 3+ |
| Radius | 1 mi | — | 1.5 mi |
| Anchor | `MAO × 85%` | — | 65% of asking |

**A real bug was found in the old formula.** `MAO × 85%` replayed on the three
real deals opens **above the asking price** on two of them — Parkwood: $50,745
anchor against a $46,000 ask. It cannot produce a lowball and is now retired.

**What this changes in the plan:** P1-d (comp production) is less urgent than
assumed — the repo already contains a working manual comp process. The gap is
that it is not executable or testable, not that it is absent. The priority
remains making standards single-sourced (`STANDARDS.md`) and the buyer side real.

---

## 11. Correction log — what I got wrong

Recording this because an audit that hides its own errors is worthless.

| Claim I made | Truth | Impact |
|---|---|---|
| Columbus had $30,000 of repairs | **$3,000–5,000.** Operator never gave $30k; I invented it | Reversed the diagnosis of the most important deal in the set |
| "Both deals died on buyer spread" | Only Cleveland and Atlanta did. **Columbus died on execution** — no buyer lined up, EMD never submitted | Pointed at the wrong fix |
| "The model would have blessed every deal you lost" | It would have **passed** Columbus correctly. It only missed Cleveland | Overstated the failure of the engine |

**The corrected picture:**

| Deal | Died at | Root cause | Fix |
|---|---|---|---|
| Columbus | execution | No buyer secured, EMD never submitted. Buyer spread was a healthy $27,800 | Buyer bench + pre-EMD checklist |
| Cleveland | buyer spread | Contract $85k, only ~$79k workable | Exit test before signing |
| Atlanta | buyer spread | $38k repairs at a $155k assignment | Exit test before signing |

**Why Columbus genuinely failed, despite good numbers:** the contract was only
**8% below asking** ($120k → $110k). At 92% of list there is no gap for an end
buyer to capture — they can buy the house themselves without a wholesaler. The
"no discount for the buyer" feedback was accurate, but it described the *seller's
discount*, not the repair burden.

Two distinct failure modes, two distinct gates. Collapsing them into one story
would have led to tightening the wrong rule.
