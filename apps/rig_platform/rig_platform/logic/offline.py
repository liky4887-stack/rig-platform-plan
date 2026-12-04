"""Offline queue model for the tablet report (review L59 offline, R1 gate: offline 7 days with no loss, L153).
This is a MODEL of the sync rules, tested by simulation. It is not a tablet app: no offline client exists yet (OPEN, docs/ANALYSES.md).
Rules: every report gets a client id on the tablet; the queue is append-only; sync is idempotent on the client id;
a second report for the same rig, date and tour with a different client id is a conflict that a person resolves, never an overwrite."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field


@dataclass(frozen=True)
class QueuedReport:
    client_id: str
    rig: str
    report_date: dt.date
    tour: str
    payload: dict = field(default_factory=dict, compare=False, hash=False)

    @property
    def slot(self):
        return (self.rig, self.report_date, self.tour)


class Server:
    def __init__(self):
        self.by_client_id = {}
        self.by_slot = {}
        self.conflicts = []
        self.fail_next = 0  # simulate a dropped connection for the next N calls

    def receive(self, r: QueuedReport) -> str:
        if self.fail_next > 0:
            self.fail_next -= 1
            raise ConnectionError("offline")
        if r.client_id in self.by_client_id:
            return "duplicate"
        owner = self.by_slot.get(r.slot)
        if owner is not None:
            self.conflicts.append((owner, r))
            return "conflict"
        self.by_client_id[r.client_id] = r
        self.by_slot[r.slot] = r.client_id
        return "stored"


class Tablet:
    def __init__(self):
        self.queue = []  # append-only
        self.acked = set()

    def create(self, r: QueuedReport):
        if any(q.client_id == r.client_id for q in self.queue):
            raise ValueError("client id already used on this tablet")
        self.queue.append(r)

    def pending(self):
        return [q for q in self.queue if q.client_id not in self.acked]

    def sync(self, server: Server) -> dict:
        """Send every pending report in order. A dropped connection stops the run; nothing is removed until the server answers."""
        out = {"stored": 0, "duplicate": 0, "conflict": 0, "stopped": False}
        for q in self.pending():
            try:
                res = server.receive(q)
            except ConnectionError:
                out["stopped"] = True
                break
            out[res] += 1
            self.acked.add(q.client_id)  # duplicate and conflict are answers too; the conflict list is kept on the server
        return out


def days_offline_without_loss(tablet: Tablet, server: Server, days: int, tours=("Tour 1", "Tour 2", "Tour 3"), rig="R1", start=dt.date(2027, 1, 1)) -> dict:
    """Create tours x days reports offline, then sync with one dropped connection in the middle and a full retry."""
    n = 0
    for d in range(days):
        for t in tours:
            n += 1
            tablet.create(QueuedReport(f"c{n}", rig, start + dt.timedelta(days=d), t))
    server.fail_next = 1
    first = tablet.sync(server)
    server.fail_next = 0
    second = tablet.sync(server)
    third = tablet.sync(server)  # a retry after success must change nothing
    return {"created": n, "stored": len(server.by_client_id), "lost": n - len(server.by_client_id), "first": first, "second": second, "third": third}
