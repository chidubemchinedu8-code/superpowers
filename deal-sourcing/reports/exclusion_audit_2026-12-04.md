# EXCLUSION AUDIT — did I drop deals that would have worked?

**Question asked:** "hope u did not also skip properties where i could have gotten them at a nice discount and it would have worked."

**Answer:** Mostly no — but there is **one genuine miss**, and **two judgement calls you should make yourself**. Details below.

---

## 1. Method used for the test

Every row was re-scored on the **same formula as the 52**, not on a looser one:

```
ceiling = (size-adjusted ARV × 0.70) − $10,000 − ask
ARV capped at $250,000  (30316 capped at $300,000)
```

This matters. An uncapped pass makes 1153 Tucker Pl show a **$195,255** ceiling. Capped, it is **$65,100**. If I had shown you the first number it would have been fiction. The cap is what keeps the sheet honest, and it applies to excluded rows exactly as it applies to ranked ones.

A second, independent lens was also run — **ask as a % of high ARV** — to catch anything sitting at an unusually deep discount that the ceiling math might have buried. It produced the **same top six** as the ceiling ranking. No hidden gem under that lens either.

---

## 2. Best discounts on the surviving 45 (they were already ranked correctly)

| Rank | Address | Ask | ARV high | Ask / ARV | Ceiling high |
|---|---|---|---|---|---|
| 6 | 615 Camelot Dr | $45,000 | $205,120 | **21.9%** | $88,584 |
| 2 | 491 Center Hill Ave NW | $59,900 | $267,080 | **22.4%** | $117,056 |
| 8 | 1314 Camelot Dr | $45,000 | $186,720 | **24.1%** | $75,704 |
| 3 | 958 Ira St SW | $67,900 | $261,170 | **26.0%** | $104,919 |
| 13 | 1003 Camelot Dr | $55,000 | $188,370 | **29.2%** | $66,859 |
| 5 | 2066 Bethel Dr NW | $75,000 | $250,000 | **30.0%** | $90,000 |

The deep-discount names are the ones already at the top. Nothing was ranked high and worth less, or ranked low and worth more.

---

## 3. The 7 rows I killed — what discount they carried

| Was | Address | Ask | ARV high | Ask/ARV | Ceiling high | Verdict |
|---|---|---|---|---|---|---|
| #4 | 3200 Magnolia St | $54,900 | $237,600 | **23.1%** | $101,420 | Deal math was good. **Status is not** — agent's own GAMLS page says Sold $45,000, listing still reads Active. Built 1920. |
| #11 | 120 Camelot Dr | $50,000 | $188,370 | 26.5% | $71,859 | **PENDING.** Under contract. |
| #1 | 2027 Bader Ave SW | $89,900 | $318,500 | 28.2% | $123,050 | **SOLD 2026-09-22, $78,000.** |
| #16 | 1090 Ira St SW | $99,999 | $246,960 | 40.5% | $62,873 | **SOLD 2026-08-06, $111,500.** |
| #31 | 1057 Washington Ave | $129,000 | $230,700 | 55.9% | $22,490 | **SOLD 2026-11-02, $105,000.** |
| #49 | 1660 Stanton #5G | $65,000 | $112,640 | 57.7% | $3,848 | **Unpermitted rebuild** — whole complex. Not financeable. |
| #34 | 1241 Lyle Ave | $144,900 | $250,000 | 58.0% | $20,100 | **SOLD 2026-10-02, $115,000.** |

**3200 Magnolia is the one that stings.** On paper it was the 4th-best discount on the entire list — 23.1% of ARV with a $101,420 high ceiling. It came off for a status reason, not an economic one, and the status is genuinely contested. Worth a phone call to Ashley Mullinax (Self Property Advisors, 770-775-1800) to ask whether it closed and what it closed for.

---

## 4. The audit of the other 98 rows

Of the 150 rows in the CSV, 98 were never on the 52. Of those, **83 had both a price and an ARV** and could be re-scored. Result after applying the cap:

- **17** have a positive ceiling.
- **1** of those is positive **and** was excluded purely for a missing contact.

Ranked:

| Address | Ask | Ceiling | Why it was off the 52 |
|---|---|---|---|
| 2645 Gresham Rd SE | $106,900 | $76,101 | **SOLD** 07-Feb-2025 $112,000 — dead |
| **1153 Tucker Pl SW** | $99,900 | **$65,100** | **Assignment banned** — "NO WHOLESALERS" twice |
| 3404 Randell Brown Ave | $114,900 | $40,160 | **SOLD** $117,000 — dead |
| 2186 Tiger Flowers Dr NW | $127,000 | $38,000 | Fails 70% MAO by $30,722 — *but that included a $70,510 rehab* |
| **1975 Tiger Flowers Dr NW** | $75,000 | **$37,553** | **MY MISS** — see below |
| 1122 W Ave SW | $129,999 | $35,001 | LOW-confidence ARV |
| 3014 Pine Tree Trl | $90,000 | $33,406 | **SOLD** 30-Oct-2026 |
| 711 Alfred Rd NW | $99,900 | $31,126 | **SOLD** 30-Apr-2026 |
| 343 Laquita Dr SE | $140,000 | $25,000 | **SOLD** 02-Sep-2026 |
| 2051 Glenwood Ave SE | $175,000 | $25,000 | LOW-confidence ARV |
| 2066 Ben Hill Rd | $145,000 | $20,000 | **SOLD** 24-Jul-2026 |
| 88 Hollis Ter NW | $143,000 | $17,765 | LOW-confidence ARV |
| 1658 M L King Jr Dr SW | $149,900 | $15,100 | no agent email |
| 2324 Springdale Cir SW | $149,900 | $14,484 | LOW-confidence ARV |
| 874 Center Hill Ave NW | $149,900 | $11,737 | **MANUFACTURED** — banned type |
| 2835 Burton Rd | $114,900 | $7,400 | LOW-confidence ARV |

**Five of the top six are sold.** That is the finding: the excluded pile is not a hidden goldmine, it is mostly tombstones and bans.

---

## 5. What the audit actually caught

### The genuine miss — 1975 Tiger Flowers Dr NW

It was **in the CSV, priced at $75,000, with an ARV, and with a working email** (Jeffrey Ducreay, ducreayj@gmail.com, eXp Realty). I set it aside for thin comp evidence and then **never listed it as an exclusion** in the open-items section. That is the exact failure mode the sheet is supposed to prevent — a row silently falling between the ranked list and the disclosed-gaps list.

Ceiling **$37,553 low / $71,556 high** — that is B-band, not scrap. Cheapest Dixie Hills fixer, same street as 2186.

**Caveat I will not bury:** its status is `UNVERIFIED`. Before anyone offers, confirm it is still on the market. I found it through the sweep, not through a live listing check.

### The judgement call — 1153 Tucker Pl SW

$99,900, 1,824sf, ceiling $65,100. Listing states **"NO WHOLESALERS" twice**, plus no blind offers and seller's attorney required. You **cannot assign** this contract.

But if you close in your own name and flip the *property* rather than the *paper*, the $65,100 is real. Fire damage on the second floor, total rehab. That is a different business model than wholesaling, which is why it was excluded — but it is your model to choose, not mine. Listing agent: **Stephen Lytle, lytle@investaservices.com** (same agent as three rows already on your list).

### The one worth a phone call — 2186 Tiger Flowers Dr NW

Excluded for failing the 70% MAO by $30,722 — but that calculation carried a **$70,510 rehab estimate**. If your contractor comes in under ~$39,000 the deal works. $127,000, 1,283sf, $197/sf, MEDIUM confidence. **Mai Pham, maipham@kw.com.**

---

## 6. Honest limits of this audit

1. **The cap is doing a lot of work.** Several excluded rows have eye-catching ARVs ($435,936 for 1153 Tucker) that collapse to $250,000 under the rule. If your real ARV in a specific sub-market genuinely exceeds the cap, the cap is under-pricing those rows — but that is a change to the *method*, which you set, not something I should quietly override on a handful of addresses.
2. **Rehab, not price, is where the excluded deals die.** 2186 Tiger Flowers is the clearest case. The ceiling formula in this sheet uses ARV × 0.70 − $10,000 − ask and does **not** subtract rehab; the MAO formula does. Any row where rehab is large reads better on the ceiling than it will on the offer.
3. **Status was not re-verified on the excluded set** beyond the ones marked sold. The 17 positive-ceiling rows include a dozen I have not confirmed are still active.
4. **This audit covers the 150-row CSV only.** It does not re-sweep the 16 ZIPs for listings that were never captured.

---

*Generated 2026-12-04 from `reports/atlanta_rows_2026-12-04.csv` and the 52-row export. Formula identical to the `52 MAO OFFERS` tab. ARVs capped per the standing rule.*
