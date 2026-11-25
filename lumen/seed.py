"""Fills a demo database with ~100 made-up leads covering every list, outcome and callback state.

Run: python -m lumen.seed [path]   (default data/demo.db, rebuilt from scratch each run)
All names, numbers and emails are fictional (555-01xx numbers, example.com emails).
"""
import random
import sys
from datetime import datetime, time, timedelta
from pathlib import Path

from .activities import log_activity
from .config import ROOT
from .contacts import add_contact
from .db import connect
from .leads import add_lead, update_lead
from .traits import add_trait

DEMO_PATH = ROOT / "data" / "demo.db"
REAL_PATH = ROOT / "data" / "lumen.db"
CALLER = "Ayrton"

PLACES = ["Northgate", "Maple Ridge", "Lakeshore", "Cedar Point", "Ironbridge", "Bayview", "Silver Creek", "Oakmont",
          "Riverside", "Pinecrest", "Stonegate", "Harbourfront", "Westfield", "Elm Valley", "Highland", "Brookside",
          "Granite Hill", "Summit", "Willow Bend", "Foxhall", "Redwood", "Clearwater", "Ashford", "Kingsway"]
KINDS = ["Cold Storage", "Plastics", "Logistics", "Metal Works", "Auto Parts", "Packaging", "Furniture", "Foods",
         "Greenhouses", "Distribution", "Fabrication", "Printing", "Self Storage", "Dental Centre", "Fitness Club",
         "Property Management", "Tool & Die", "Paper Products", "Bakery", "Textiles"]
SUFFIX = ["Inc.", "Ltd.", "Co.", "Group", "Corp.", ""]
CHAINS = {"Haneco": ["Markham", "Vaughan", "Mississauga"], "JWL": ["Elk Grove", "Schaumburg"]}
FIRST = ["Alex", "Priya", "Marco", "Dana", "Kevin", "Sofia", "Raj", "Erin", "Tom", "Mei", "Luis", "Grace", "Omar",
         "Hannah", "Victor", "Nadia", "Paul", "Chloe", "Derek", "Aisha", "Brian", "Leah", "Sam", "Tara"]
LAST = ["Fielding", "Moreau", "Kowalski", "Brennan", "Okafor", "Lindqvist", "Patel", "Hughes", "Castillo", "Nguyen",
        "Becker", "Rossi", "Sato", "Delgado", "Murphy", "Novak", "Chen", "Abbott"]
DM_TITLES = ["Owner", "President", "Facilities Manager", "Plant Manager", "Operations Director", "Maintenance Manager"]
OTHER_TITLES = ["Office Admin", "Bookkeeper", "Purchasing", "Sales Rep", "HR Coordinator"]
LISTS = {"Haneco": ["Ontario List 1", "Ontario List 2", "Ontario List 3", "Ontario List 4", "Other Provinces"],
         "JWL": ["Chicago List 1", "Chicago List 2"], "Exceledy": ["Texas Pilot"]}
FOLLOW_LIST = {"Haneco": "Follow-up Canada", "JWL": "Follow-up Chicago", "Exceledy": "Follow-up Texas"}
STREETS = ["Industrial Pkwy", "Commerce Dr", "Steeles Ave", "Highway 7", "Warehouse Rd", "Lakeview Blvd", "Mill St"]
NOTES = {
    "VM": [None, None, "No answer", "Left VM", "Full mailbox"],
    "RCP": ["Reception won't transfer", "Asked to send info first", "Gave name of facilities guy", "Said owner is out"],
    "WP": ["He left in the summer, ask for facilities", "Handles HR only", "Retired last month"],
    "BUSY": ["Busy this week, call Thursday", "In a meeting, wants a call next week", "Interested, quoting season"],
    "EREQ": ["Send the rebate one-pager", "Wants pricing by email", "Email the case study"],
    "EMAILED": ["Sent rebate overview", "Sent case study + calendar link"],
    "NI": ["Not interested right now", "Just renewed lease, no budget", "Happy with current setup"],
    "BKD": ["Booked site visit", "Booked online intro"],
    "HAS": ["Already LED throughout", "Installed solar last year"],
    "BAD": ["Number disconnected"],
    "DNC": ["Asked to be removed from list"],
    "CALLBACK": ["Asked to call back", "Wants to talk after budget meeting", "Call back to reschedule meeting"],
}

# How many leads of each story. Sums to 100.
STORIES = {"fresh": 22, "vm_streak": 12, "gatekeeper": 8, "wrong_person": 5, "busy": 8, "cb_overdue": 3,
           "cb_today": 3, "cb_upcoming": 3, "cb_expecting": 3, "flaky": 3, "email": 6, "not_interested": 6,
           "booked": 7, "reschedule": 4, "has": 4, "closed_bad": 3}


class Seeder:
    def __init__(self, conn, now, rng):
        self.conn, self.now, self.rng, self.n = conn, now, rng, 0

    def when(self, days_ago, hour=None):
        d = self.now.date() - timedelta(days=days_ago)
        while d.weekday() > 4:  # calls only on weekdays
            d -= timedelta(days=1)
        return datetime.combine(d, time(hour or self.rng.randint(9, 16), self.rng.choice([5, 20, 35, 50])))

    def day(self, offset):
        return (self.now.date() + timedelta(days=offset)).isoformat()

    def phone(self):
        self.n += 1
        return f"416-555-01{self.n % 100:02d}"

    def company(self, brand, i):
        chain = CHAINS.get(brand)
        if chain and i % 9 == 0:  # some leads are branches of the same company
            return f"{self.rng.choice(PLACES[:4])} {self.rng.choice(KINDS[:3])} - {self.rng.choice(chain)}"
        return " ".join(filter(None, [self.rng.choice(PLACES), self.rng.choice(KINDS), self.rng.choice(SUFFIX)]))

    def lead(self, i, source="new"):
        brand = self.rng.choices(["Haneco", "JWL", "Exceledy"], [6, 3, 1])[0]
        name = self.company(brand, i)
        while self.conn.execute("SELECT 1 FROM leads WHERE name = ?", (name,)).fetchone():  # names are unique
            name = self.company(brand, i + 1)
        products = self.rng.sample(["Solar", "Lighting", "BESS", "EV Charging"], self.rng.choice([1, 1, 2, 3]))
        lst = FOLLOW_LIST[brand] if source == "follow-up" else self.rng.choice(LISTS[brand])
        lead = add_lead(self.conn, name, brand, products, source, lst, self.phone(), now=self.when(40 + i % 30))
        update_lead(self.conn, lead, address=f"{self.rng.randint(10, 999)} {self.rng.choice(STREETS)}",
                    facility_size=f"{self.rng.choice([8, 15, 25, 40, 60, 120])},000 sq ft")
        if name.count(" - ") or self.rng.random() < 0.08:
            add_trait(self.conn, lead, "Multi-site")
        if self.rng.random() < 0.2:
            add_trait(self.conn, lead, self.rng.choice(["Owns building", "Budget-tight", "Construction/renovation underway"]))
        return lead

    def person(self, lead, dm=True, status=None, title=None):
        first, last = self.rng.choice(FIRST), self.rng.choice(LAST)
        title = title or self.rng.choice(DM_TITLES if dm else OTHER_TITLES)
        kind = self.rng.choice(["direct", "mobile", None])
        return add_contact(self.conn, lead, f"{first} {last}", title, kind and self.phone(),
                           f"{first.lower()}.{last.lower()}@example.com" if dm else None,
                           self.rng.choice([None, None, str(self.rng.randint(100, 399))]), kind, status=status)

    def call(self, lead, days_ago, outcome, contact=None, note=..., **kw):
        note = self.rng.choice(NOTES.get(outcome, [None])) if note is ... else note
        log_activity(self.conn, lead, outcome, contact, note, CALLER, now=self.when(days_ago), **kw)

    def vms(self, lead, start, count, contact=None):
        for k in range(count):
            self.call(lead, start - 2 * k, "VM", contact)
        return start - 2 * count

    def build(self, story, i):
        rng, call = self.rng, self.call
        follow = story in ("busy", "email", "flaky") or story.startswith("cb_") or rng.random() < 0.15
        lead = self.lead(i, "follow-up" if follow and story != "fresh" else "new")
        if story == "fresh":
            if rng.random() < 0.6:
                self.person(lead, dm=rng.random() < 0.7)
            return
        dm = self.person(lead)
        if story == "vm_streak":
            self.vms(lead, 20, rng.randint(2, 6), dm if rng.random() < 0.5 else None)
        elif story == "gatekeeper":
            rcp = self.person(lead, status="reception", title="Reception")
            d = self.vms(lead, 25, rng.randint(0, 2))
            call(lead, d, "RCP", rcp)
            if rng.random() < 0.5:
                call(lead, d - 3, "RCP", rcp, note="Gave name and direct line")
                add_trait(self.conn, lead, "Gatekeeper-friendly", rcp)
        elif story == "wrong_person":
            old = self.person(lead, dm=False)
            call(lead, 18, "WP", old)
            update_lead(self.conn, lead, main_contact_id=dm)
            call(lead, 9, "VM", dm)
        elif story == "busy":
            d = self.vms(lead, 22, rng.randint(0, 3), dm)
            call(lead, d, "BUSY", dm, callback_date=self.day(rng.choice([-3, 0, 2, 5])))
            add_trait(self.conn, lead, "Nice", dm)
        elif story.startswith("cb_") or story == "flaky":
            d = self.vms(lead, 26, rng.randint(1, 3), dm)
            if story == "flaky":
                for _ in range(2):  # promised to call back, never did
                    call(lead, d, "CALLBACK", dm, callback_date=self.day(-(d - 2)), expecting_call=True)
                    d -= 2
                    call(lead, d, "VM", dm, called_back=False)
                    d -= 2
            offset = {"cb_overdue": -2, "cb_today": 0, "cb_upcoming": rng.randint(2, 6), "cb_expecting": 1,
                      "flaky": -1}[story]
            call(lead, max(d, 1), "CALLBACK", dm, callback_date=self.day(offset),
                 callback_time=rng.choice([None, "10:00", "14:30"]),
                 expecting_call=story in ("cb_expecting", "flaky"))
            if rng.random() < 0.3:
                add_trait(self.conn, lead, "Decision-maker", dm)
        elif story == "email":
            call(lead, 15, "EREQ", dm)
            call(lead, 14, "EMAILED", dm)
            if rng.random() < 0.5:
                call(lead, 6, "VM", dm)
        elif story == "not_interested":
            days = rng.choice([10, 30, 95, 120])  # some are old enough to retry
            call(lead, days, "NI", dm)
            if rng.random() < 0.4:
                add_trait(self.conn, lead, rng.choice(["Rude", "Has concerns"]), dm,
                          note="Worried about install disruption" if rng.random() < 0.5 else None)
            if rng.random() < 0.3:
                update_lead(self.conn, lead, label="poor")
        elif story in ("booked", "reschedule"):
            d = self.vms(lead, 30, rng.randint(0, 3), dm)
            call(lead, d, "BKD", dm)
            appt = datetime.combine(self.now.date() + timedelta(days=rng.randint(-5, 12)), time(rng.choice([10, 13, 15])))
            update_lead(self.conn, lead, appt_at=appt.isoformat(timespec="minutes"),
                        meeting_type=rng.choice(["In-person", "Online", "Phone"]), main_contact_id=dm)
            add_trait(self.conn, lead, "Decision-maker", dm)
            if story == "reschedule":
                call(lead, 2, "CALLBACK", dm, note="Needs to move the meeting", callback_date=self.day(rng.randint(0, 4)))
            elif rng.random() < 0.4:
                update_lead(self.conn, lead, label="good")
        elif story == "has":
            call(lead, rng.randint(5, 40), "HAS", dm)
        elif story == "closed_bad":
            call(lead, rng.randint(5, 40), rng.choice(["BAD", "DNC"]), dm)


def seed(conn, now=None, rng_seed=7):
    """Adds the demo leads to conn. Returns how many were added."""
    s = Seeder(conn, now or datetime.now(), random.Random(rng_seed))
    stories = [k for k, n in STORIES.items() for _ in range(n)]
    s.rng.shuffle(stories)
    for i, story in enumerate(stories):
        s.build(story, i)
    return len(stories)


def main(path=DEMO_PATH):
    path = Path(path).resolve()
    if path == REAL_PATH.resolve():
        sys.exit("Refusing to seed the real database. Use data/demo.db.")
    path.unlink(missing_ok=True)
    conn = connect(path)
    print(f"Added {seed(conn)} demo leads to {path}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
