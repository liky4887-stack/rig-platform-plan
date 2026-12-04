"""Daily report, IADC DDR Plus core fields, signed by the company man (review L59, L128, L132 to L134)."""
import json

import frappe
from frappe.model.document import Document

from rig_platform.logic import daily_report as dr
from rig_platform.logic import signature as sg


class DailyReport(Document):
    def validate(self):
        dr.check_tour(self.tour)
        self.total_daywork = dr.total_daywork(self.hours_contractor_dp, self.hours_operator_dp, self.hours_without_dp, self.hours_standby)
        acts = [dr.Activity(_dt(a.start_time), _dt(a.end_time), int(a.operation_code or 0), a.remarks or "") for a in self.activities]
        problems = dr.check_time_log(acts, _dt(self.tour_start), _dt(self.tour_end)) + dr.check_crew(
            [{"name": c.crew_name, "hours": c.hours} for c in self.crew]
        )
        if problems:
            frappe.throw(_msg("<br>".join(problems)))

    def _signed_payload(self) -> dict:
        body = self.payload
        if isinstance(body, str):
            body = json.loads(body or "{}")
        return {
            "rig": self.rig,
            "report_date": str(self.report_date),
            "tour": self.tour,
            "tour_start": str(self.tour_start),
            "tour_end": str(self.tour_end),
            "hours": [self.hours_contractor_dp, self.hours_operator_dp, self.hours_without_dp, self.hours_standby],
            "activities": [[str(a.start_time), str(a.end_time), a.operation_code, a.remarks or ""] for a in self.activities],
            "crew": [[c.crew_position, c.employee_number, c.crew_name, c.hours, c.injured_initially, c.injured_this_tour] for c in self.crew],
            "days_since_lta": self.days_since_lta,
            "other": body or {},
        }

    def before_submit(self):
        if not self.signed_by:
            frappe.throw(_msg("A signer is required to submit a daily report"))
        rec = sg.sign_record(self.rig, str(self.report_date), self.signed_by, self.app_build or "", self._signed_payload(), self.signer_role or "Company man")
        self.fingerprint = rec.fingerprint

    def on_update_after_submit(self):
        # explicit audit line when the reopen reason is written (works even if the Version log is off); owner-added, research item 2
        before = self.get_doc_before_save()
        old = (before.get("reopen_reason") if before else "") or ""
        if (self.reopen_reason or "").strip() and self.reopen_reason != old:
            self.add_comment("Info", "Reopen reason: " + self.reopen_reason)

    def before_cancel(self):
        # a signed report is locked by Frappe; reopening is a cancel and needs a written reason (owner-added, research item 2). Frappe keeps the Version log.
        if not (self.reopen_reason or "").strip():
            frappe.throw(_msg("A written reason is required to reopen a signed report"))


def _dt(value):
    from frappe.utils import get_datetime

    return get_datetime(value)


def _msg(text):
    import frappe

    from rig_platform.logic.messages import translate

    return translate(text, getattr(frappe.local, "lang", "ar") or "ar")
