"""Guards on the shipped Cleveland deliverables.

These exist because the same class of error happened three times: a
hand-typed row number put eight phone numbers on the wrong houses, the
address column was dropped from a rebuild, and the assignment-blocked
flags silently went missing. Each time the artifact still looked correct.

The tests below do not check that a file exists. They check that the
content still agrees with the source of record.
"""
import csv
import json
import os
import re
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENTS = os.path.join(HERE, "data", "agents", "cleveland_agents.json")
REBUILT = os.path.join(HERE, "reports", "cleveland_rows_rebuilt_2026-12-04.csv")
WORKSHEET = os.path.join(HERE, "reports", "offer_worksheet_2026-12-04.md")
CALL_SHEET = os.path.join(HERE, "reports", "call_sheet_2026-12-04.md")
BREAKEVEN = os.path.join(HERE, "reports", "breakeven_arv_2026-12-04.md")

# Rows the listing itself bans assignment or wholesaling on, plus the short
# sale and the "and/or assigns rejected" listing.
EXPECTED_BLOCKED = {
    "8111 Force Ave", "10111 Gibson Ave", "3325 E 49th St", "4667 Avery Ave",
    "4368 W 28th St", "1758 Algonac", "3261 W 88th St", "1929 W 57th St",
    "3429 Martin Luther King Jr Dr", "3185 W 58th St", "9501 Anderson Ave",
    # Verified 2026-12-04. Marble was published as clean and sat at rank 11 on the
    # send list; 9814 Gibson carries "No wholesalers. No Seller financing."
    "7611 Marble Ave", "9814 Gibson Ave",
}


def _rows():
    with open(REBUILT) as fh:
        return {r["address"]: r for r in csv.DictReader(fh)}


@unittest.skipUnless(os.path.exists(REBUILT), "deliverables not built")
class TestRebuiltList(unittest.TestCase):
    def test_row_counts(self):
        # 68 screened on the first pass (53 REVIEW / 15 REJECT). 19 new finds
        # were appended on 2026-12-04 (18 REVIEW / 1 REJECT), taking it to
        # 71 REVIEW / 16 REJECT. The repair pass then demoted 8 rows on recorded
        # facts: 4 stale statuses (SOLD), 3 assignment blocks that had been
        # marked clean, and 7611 Marble once its remarks were re-read.
        rows = list(_rows().values())
        self.assertEqual(len(rows), 97)
        self.assertEqual(sum(1 for r in rows if r["verdict"] == "REVIEW"), 73)
        self.assertEqual(sum(1 for r in rows if r["verdict"] == "REJECT"), 24)

    def test_address_column_is_populated(self):
        # Regression: a rebuild once shipped with every address blank.
        for addr in _rows():
            self.assertTrue(addr.strip(), "blank address in rebuilt list")

    def test_assignment_blocks_are_not_lost(self):
        # Regression: these flags went missing once and the sheet still looked fine.
        blocked = {a for a, r in _rows().items() if r["assignment_screen"] == "BLOCKED"}
        self.assertEqual(blocked, EXPECTED_BLOCKED)

    def test_contacts_match_agent_sweep(self):
        with open(AGENTS) as fh:
            agents = json.load(fh)
        for addr, row in _rows().items():
            if addr not in agents:
                continue
            self.assertEqual(row["phone"], agents[addr].get("phone", ""), addr)
            self.assertEqual(row["email"], agents[addr].get("email", ""), addr)


@unittest.skipUnless(os.path.exists(WORKSHEET), "worksheet not built")
class TestOfferWorksheet(unittest.TestCase):
    def _part_b_rows(self):
        with open(WORKSHEET) as fh:
            text = fh.read()
        section = text.split("## Part B")[1].split("## Part C")[0]
        out = []
        for line in section.splitlines():
            if not line.startswith("| ") or "---" in line or "Address | Ask" in line:
                continue
            cells = [c.strip() for c in line.split("|")]
            out.append(cells)
        return out

    def test_contacts_agree_with_source(self):
        with open(AGENTS) as fh:
            agents = json.load(fh)
        checked = 0
        for cells in self._part_b_rows():
            addr = cells[1]
            if addr not in agents:
                continue
            checked += 1
            expected_phone = agents[addr].get("phone", "")
            if expected_phone:
                self.assertIn(expected_phone, cells[4], f"{addr} phone drifted")
            expected_email = agents[addr].get("email", "")
            if expected_email:
                self.assertIn(expected_email.split(" ")[0], cells[5], f"{addr} email drifted")
        self.assertGreater(checked, 25)

    def test_switchboards_are_labelled(self):
        # A brokerage switchboard must never read as the agent's cell.
        with open(AGENTS) as fh:
            agents = json.load(fh)
        for cells in self._part_b_rows():
            addr = cells[1]
            if addr in agents and "(office)" in agents[addr].get("phone", ""):
                self.assertIn("office", cells[4].lower(), f"{addr} lost its office marker")

    def test_no_duplicate_properties(self):
        addrs = [c[1] for c in self._part_b_rows()]
        self.assertEqual(len(addrs), len(set(addrs)))


@unittest.skipUnless(os.path.exists(CALL_SHEET), "call sheet not built")
class TestCallSheet(unittest.TestCase):
    def test_blocked_properties_are_not_callable(self):
        with open(CALL_SHEET) as fh:
            text = fh.read()
        callable_section = text.split("## 2. Call this week")[1].split("## 3. Parked")[0]
        for addr in EXPECTED_BLOCKED:
            if addr in _rows():  # only REVIEW rows can appear as callable
                self.assertNotIn(addr, callable_section, f"{addr} is blocked but still callable")


@unittest.skipUnless(os.path.exists(BREAKEVEN), "break-even table not built")
class TestBreakeven(unittest.TestCase):
    def test_arithmetic(self):
        with open(BREAKEVEN) as fh:
            text = fh.read()
        rows = _rows()
        checked = 0
        for line in text.splitlines():
            if not line.startswith("|"):
                continue
            cells = [c.strip().replace("**", "") for c in line.split("|")]
            if len(cells) < 6 or cells[1] not in rows:
                continue
            ask = float(cells[2].replace("$", "").replace(",", ""))
            self.assertAlmostEqual(ask, float(rows[cells[1]]["price"]), delta=1)
            # column 5 is the repairs=$15k break-even
            be = float(cells[5].replace("$", "").replace(",", ""))
            expected = (ask + 15_000 + 15_000) / 0.67
            self.assertAlmostEqual(be, expected, delta=60)
            checked += 1
        self.assertGreater(checked, 20)


SEND_LIST = os.path.join(HERE, "reports", "send_list_2026-12-04.md")


@unittest.skipUnless(os.path.exists(SEND_LIST), "send list not built")
class TestSendList(unittest.TestCase):
    def _ranked(self):
        with open(SEND_LIST) as fh:
            text = fh.read()
        section = text.split("## Ranked by the bar")[1].split("## The four I would")[0]
        out = []
        for line in section.splitlines():
            if not line.startswith("| ") or "---" in line or "Address | Ask" in line:
                continue
            out.append([c.strip().replace("**", "") for c in line.split("|")])
        return out

    def test_nothing_blocked_is_on_the_send_list(self):
        # The whole point of the list: a banned-assignment property must never
        # appear as something to send an offer to.
        rows = _rows()
        for cells in self._ranked():
            addr = cells[2]
            if addr in rows:
                self.assertNotEqual(rows[addr]["assignment_screen"], "BLOCKED", addr)

    def test_every_ranked_property_has_a_direct_email(self):
        with open(AGENTS) as fh:
            agents = json.load(fh)
        for cells in self._ranked():
            self.assertTrue(agents.get(cells[2], {}).get("email", ""), cells[2])

    def test_asks_match_source(self):
        rows = _rows()
        for cells in self._ranked():
            addr = cells[2]
            if addr not in rows:
                continue
            ask = float(cells[3].replace("$", "").replace(",", ""))
            self.assertAlmostEqual(ask, float(rows[addr]["price"]), delta=1, msg=addr)

    def test_unverified_status_is_disclosed(self):
        # 8100 Simon was UNVERIFIED; the list must say so rather than imply live.
        with open(SEND_LIST) as fh:
            text = fh.read()
        rows = _rows()
        for cells in self._ranked():
            addr = cells[2]
            if addr in rows and rows[addr]["status_verified"] == "UNVERIFIED":
                self.assertIn("UNVERIFIED", " ".join(cells), f"{addr} hides its unverified status")


if __name__ == "__main__":
    unittest.main()
