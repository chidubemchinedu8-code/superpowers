# Memphis SFR under $100k — full sweep

**890 rows · 26 ZIPs · 461 active · 57 TAKE · 142 THIN · 151 NEGOTIATE · 86 WATCH**

Source of record: realtor.com `/type-single-family-home`, price-band sliced.

---

## Correction: this tool no longer models rehab

The previous version of this report ranked 19 TAKEs by profit at a rehab cost
per square foot that I invented. That was wrong. **Rehab is the operator's
number, not the tool's.** Every profit figure in the previous run was
dominated by a cost nobody had established — and on 879 of 890 rows there was
no condition language at all, so the tier behind that cost was itself a guess.

The fix is not deleting the line and ranking on profit. Deleting it turns every
row into an imaginary $80,000 winner, because the largest real cost is missing.
So profit is gone from the grading and a **budget** replaces it:

```
rehab_budget = 0.70 × ARV_low − fee − ask
```

The same arithmetic rearranged. Instead of *"this will cost $34,000 to fix"*,
the sheet says *"you have $34,000 of room before this deal stops paying."*
You spend that budget with your own contractor's numbers.

**This is why the TAKE count went from 19 to 57.** The old number was not the
truth about the market; it was my rehab guess doing the filtering. Houses that
were being dropped for having $34k of "rehab" applied to them now show the
$34k as room they have.

## How to read a row

| Column | Meaning |
|---|---|
| `REHAB_BUDGET` | What your rehab can cost before the deal stops paying. Negative = ask is too high. |
| `ceiling_assign` | Most you can pay via assignment and still take the fee. |
| `ceiling_double_close` | Same, less real transactional funding cost. |
| `CONDITION_RISK` | Label only — TURNKEY / FAIR / LIGHT / DISTRESSED / SHELL / unread. Prices nothing. |
| `TIER_SOURCE` | `OPERATOR` if the listing actually said something about condition, `INFERRED` if not. |

**879 of 890 are `INFERRED`.** That column is the honest one. A row that says
`UNKNOWN_ASSUMED_LIGHT` has not been inspected and nobody knows what is inside.

## Grading

| Band | Rule |
|---|---|
| **TAKE** | budget ≥ $25,000 at the ask |
| **THIN** | $0 ≤ budget < $25,000 — clears, too little room to fund the work |
| **NEGOTIATE** | budget negative, gap ≤ 25% of ask |
| **WATCH** | gap ≤ 40% of ask |
| **PASS** | worse than 40% |

The $25,000 floor is a judgement, not a law. It is `min_rehab_budget_take` in
`config/buybox.memphis.json` — raise it and the list tightens, lower it and it
loosens. It is not a rule about what work costs.

## Top 15 by budget

| ADDRESS | ZIP | ASK | SQFT | ARV LOW | BUDGET |
|---|---|---|---|---|---|
| 1021 Chelsea Ave | 38107 | $37,500 | 2,304 | $161,741 | **$65,719** |
| 1204 Bammel Ave | 38107 | $3,500 | 784 | $112,896 | **$65,527** |
| 890 Craft Rd | 38116 | $65,000 | 2,999 | $198,834 | **$64,184** |
| 2849 Harvard Ave | 38112 | $38,700 | 1,016 | $154,686 | $59,580 |
| 1732 Farrington St | 38109 | $10,000 | 969 | $112,404 | $58,683 |
| 953 Clack Pl | 38126 | $15,000 | 1,205 | $117,488 | $57,242 |
| 2356 Dexter Ave | 38108 | $19,000 | 1,895 | $120,806 | $55,564 |
| 177 Modder Ave | 38109 | $25,000 | 1,235 | $128,440 | $54,908 |
| 993 Alaska St | 38107 | $27,000 | 1,000 | $130,500 | $54,350 |
| 1836 Farrington St | 38109 | $20,000 | 1,155 | $120,120 | $54,084 |
| 2426 Hunter Ave | 38108 | $5,500 | 910 | $98,962 | $53,773 |
| 250 E Alston Ave | 38126 | $25,000 | 1,299 | $126,652 | $53,656 |
| 5191 Orangewood Rd | 38134 | $49,900 | 1,802 | $160,828 | $52,680 |
| 140 Cedar Ave | 38107 | $45,000 | 1,295 | $151,515 | $51,060 |
| 2481 Peres Ave | 38108 | $19,990 | 1,044 | $113,535 | $49,484 |

A $65,719 budget on a $37,500 ask does not mean the house needs $65k. It means
$65k is the ceiling — if your number comes in under it, the deal works.

## Where the TAKEs live

| ZIP | TAKE |
|---|---|
| 38109 | 14 |
| 38108 | 13 |
| 38106 | 8 |
| 38107 | 7 |
| 38112 | 4 |
| 38126 / 38134 / 38114 | 2 each |
| 38115 / 38116 / 38117 / 38118 / 38127 | 1 each |

38109 and 38108 still hold half the list. 38107 — never swept before this run —
holds 7 from 14 active rows, the best hit rate in the city.

## Coverage

| ZIP | Realtor total | In sheet | Status |
|---|---|---|---|
| 38106 | 102 | 123 | COMPLETE |
| 38107 | 16 | 24 | COMPLETE <$75k |
| 38108 | 63 | 98 | COMPLETE |
| 38109 | 152 | 100 | 3 bands closed |
| 38111 | 35 | 49 | COMPLETE <$75k |
| 38112 | 4 | 9 | COMPLETE |
| 38114 | 41 | 75 | COMPLETE |
| 38115 | 4 | 28 | COMPLETE <$75k |
| 38116 | 6 | 29 | COMPLETE <$75k |
| 38117 | 2 | 7 | COMPLETE <$100k |
| 38118 | 26 | 58 | COMPLETE <$75k |
| 38122 | 4 | 24 | COMPLETE <$75k |
| 38126 | 4 | 18 | **EXHAUSTED** |
| 38128 | 15 | 22 | COMPLETE <$75k |
| 38134 | 0 | 15 | **ZERO — closed** |
| 38103/04/05/19/20/25/31/33/35/41 | — | 35 | condo-only / no sub-$100k |

## What to do with this

The budget column is a **filter, not an answer**. Work it in this order:

1. Sort by budget. Everything under $25,000 can be ignored until the ask moves.
2. On the survivors, your own rehab number decides — the tool has no opinion.
3. `TIER_SOURCE = INFERRED` means nobody has looked. The 11 `OPERATOR` rows
   are the only ones where a listing actually said something about condition.
