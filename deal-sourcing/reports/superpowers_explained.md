# What this system actually does

Plain English. No jargon, and no claiming more than is true.

---

## The problem it solves

You had 68 Cleveland properties that looked like deals. Looking at 68 properties
is not work — it is a way of avoiding work. The real question was never "which
of these look good". It was **"which of these can I act on today, and which will
waste my Saturday"**.

This system answers that second question, and nothing more.

---

## What it does, in four steps

**1. Screens.** It reads each listing and drops the ones that cannot work. A
property listed at 131% of what the finished house can support does not need a
walk-through — it needs to be deleted. Fifteen of the 68 went out this way.

**2. Checks whether you are allowed to do the deal at all.** Nine of the
remaining listings say, in writing, that the seller will not accept assignment
contracts or offers from wholesalers. Some say lowball offers will be rejected
unread. A house where the seller has banned your business model is not a lead at
105% of your target — it is a dead end, and no amount of negotiating changes it.

**3. Finds the phone number.** This is unglamorous and it is where most of the
value was. Of 53 properties that survived screening, **one** had a usable
contact. The rest were listed by a broker name and nothing else. You cannot buy
a house from a brokerage. That gap is now closed for 49 of 53.

**4. Tells you what to do next.** Every row now carries a verdict: call today,
call this week, or do not call. Not "review" — an instruction.

---

## The three numbers everything rests on

```
ceiling = 0.70 x ARV
all-in  = assignment + repairs + 3% of ARV
spread  = ARV - all-in          GO if spread >= 15,000
```

**Why 70%.** You want to be able to exit at a price that leaves a buyer of
*your* finished house a reason to buy it, and still have room for the things
that always go wrong. 70% is the working assumption, not a law of physics.

**Why 3%.** Fees, title, and the cost of holding the property while it closes.

**Why $15,000.** Below that, one surprise — a sewer line, a roof, a tenant who
stops paying — eats the entire profit. A deal that cannot absorb one surprise is
not a deal, it is a coin flip.

---

## The one thing it deliberately refuses to do

**It will not give you an ARV.** Not because it cannot, but because a made-up
ARV is worse than no number at all. An invented ARV makes every downstream
number look precise and correct while being built on nothing.

There is a scar behind this rule. Earlier in this project an ARV was assumed
rather than checked, and it was wrong by a factor of six. Every number that
depended on it was wrong too, and they all looked fine.

So the ARV columns stay empty, and instead you get the **break-even table**: for
each property, the ARV it *would have to reach* for the deal to clear $15,000,
at four different repair budgets. That number needs no estimate to be useful.
You walk the house, get a repair figure, look up the bar, and ask one question:
**would this house, finished, sell for at least that?**

---

## Why there are zero "PASS" properties

Fifty-three survived screening and **none** passed. That looks like failure. It
is not.

"PASS" requires two things this system does not have: an underwritten ARV and a
priced repair budget. Both are yours. Until you walk a property and put real
numbers in, it is honest to call it REVIEW and dishonest to call it PASS.

**Fifty-three REVIEW is not fifty-three offers.** It is 27 phone calls and 26
reasons not to bother. The number that matters is the first one.

---

## What it is not

- **It is not a comp set.** The ARVs are unproven. The break-even table tells
  you what to prove, not what is true.
- **It is not a negotiation strategy.** It tells you the ceiling. Getting under
  it is a conversation with a human.
- **It is not current.** Prices and statuses move. Five properties on this list
  sold or went under contract *during* the sweep. Always confirm status by
  phone before spending an hour on a property.
- **It is not a substitute for walking the house.** Nothing here replaces
  standing in the basement.

---

## How it stays honest

Every contact in the deliverables was checked against a single source file, cell
by cell, before shipping — because the first time it was done by hand, eight
phone numbers landed on the wrong houses and the sheet still looked correct.

The rule that came out of that: **a populated cell is not a correct cell.** Data
written by hand into a numbered row is data waiting to be wrong. It is written
by row identity now, and verified by reading it back.

That is the standard: not "does it look right", but "was it read back and
compared".
