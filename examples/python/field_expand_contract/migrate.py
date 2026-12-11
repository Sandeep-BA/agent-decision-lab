"""Expand and contract a column that agent tools write, with approved calls still in flight.
Author: Sandeep Belgavi. SQLite in memory; synthetic Belgavi's Book Store cases; no model is called."""
from __future__ import annotations
import json, re, sqlite3, sys

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")
PHONE = re.compile(r"^\+?[0-9][0-9 -]{7,}$")

def split_contact(value: str):
    v = value.strip()
    if EMAIL.match(v):
        return v.lower(), None
    if PHONE.match(v):
        return None, re.sub(r"[ -]", "", v)
    return None, None

class Store:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("create table cases(id text primary key, contact text)")
        self.phase = "start"
        self.old_shape_writes = []      # (case, phase) writes that arrived with the old argument
        self.rejected = []
    def expand(self):
        self.db.execute("alter table cases add column contact_email text")
        self.db.execute("alter table cases add column contact_phone text")
        self.phase = "expanded"
    def backfill(self):
        rows = self.db.execute("select id, contact from cases where contact is not null and contact_email is null and contact_phone is null").fetchall()
        for cid, contact in rows:
            e, p = split_contact(contact)
            self.db.execute("update cases set contact_email=?, contact_phone=? where id=?", (e, p, cid))
        return len(rows)
    def switch_reads(self):
        self.phase = "reads_switched"
    def contract(self):
        self.db.execute("alter table cases drop column contact")
        self.phase = "contracted"

    # The tool adapter: the only code that writes this table on behalf of agents.
    def update_contact(self, case_id: str, args: dict):
        if "contact" in args and "contact_email" not in args and "contact_phone" not in args:
            if self.phase != "start":
                self.old_shape_writes.append((case_id, self.phase))
            if self.phase == "contracted":
                self.rejected.append((case_id, "old argument after contract"))
                return {"ok": False, "error": "contact was split into contact_email and contact_phone; resubmit"}
            e, p = split_contact(args["contact"])
        else:
            e, p = args.get("contact_email"), args.get("contact_phone")
        self.db.execute("insert into cases(id) values (?) on conflict(id) do nothing", (case_id,))
        if self.phase in ("expanded", "reads_switched"):
            legacy = args.get("contact") or e or p
            self.db.execute("update cases set contact=?, contact_email=?, contact_phone=? where id=?", (legacy, e, p, case_id))
        elif self.phase == "contracted":
            self.db.execute("update cases set contact_email=?, contact_phone=? where id=?", (e, p, case_id))
        else:
            self.db.execute("update cases set contact=? where id=?", (args.get("contact") or e or p, case_id))
        return {"ok": True}

    def read_contact(self, case_id: str):
        if self.phase in ("reads_switched", "contracted"):
            e, p = self.db.execute("select contact_email, contact_phone from cases where id=?", (case_id,)).fetchone()
            return {"contact_email": e, "contact_phone": p}
        return {"contact": self.db.execute("select contact from cases where id=?", (case_id,)).fetchone()[0]}

def scenario(contract_gate: str):
    """contract_gate: 'calendar' drops the column after a fixed date; 'drained' waits until no
    old-shape write has arrived for one full approval window and no approved old-shape call is pending."""
    s = Store()
    for i, c in enumerate(["geetha@example.com", "+91 98450 00001", "tanishka@example.org"], 1):
        s.update_contact(f"CASE-62{i:02}", {"contact": c})
    # Two agent runs proposed old-shape calls that wait for approval (durable runs, approved later).
    pending = [("CASE-6210", {"contact": "jenya@example.com"}), ("CASE-6211", {"contact": "+91 98450 00002"})]
    s.expand()
    s.update_contact("CASE-6204", {"contact_email": "dinky@example.com"})   # new tool schema
    s.update_contact("CASE-6205", {"contact": "hansini@example.net"})       # session pinned to old schema
    backfilled = s.backfill()
    s.switch_reads()
    timeline = []
    if contract_gate == "calendar":
        s.contract(); timeline.append("contracted on the planned date")
        for cid, args in pending:
            timeline.append(f"{cid}: {s.update_contact(cid, args)}")
    else:
        for cid, args in pending:
            timeline.append(f"{cid}: {s.update_contact(cid, args)}")
        last_old = len(s.old_shape_writes)
        # one quiet approval window with only new-shape calls
        s.update_contact("CASE-6212", {"contact_phone": "+919845000003"})
        assert len(s.old_shape_writes) == last_old
        s.contract(); timeline.append("contracted after a quiet window and an empty approval queue")
    reads = {cid: s.read_contact(cid) for cid in ("CASE-6201", "CASE-6202", "CASE-6205", "CASE-6210", "CASE-6211")
             if s.db.execute("select 1 from cases where id=?", (cid,)).fetchone()}
    return {"gate": contract_gate, "backfilled_rows": backfilled, "old_shape_writes": s.old_shape_writes,
            "rejected_after_contract": s.rejected, "timeline": timeline, "reads": reads}

if __name__ == "__main__":
    json.dump({"calendar": scenario("calendar"), "drained": scenario("drained")}, sys.stdout, indent=1)
    print()
