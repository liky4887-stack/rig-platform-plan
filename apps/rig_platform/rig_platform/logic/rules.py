"""Where each rule comes from in the review file (data/source/consolidated-review-plan-v3-12.md).

Each entry is (line, text that must be on that line). tests/test_rule_trace.py checks every entry
against the file, so a rule cannot point at a line that does not say it.
"""

RULES = {
    "three_statuses": (42, "Every rig is always in one of three states: operating, being prepared or idle"),
    "twelve_rigs": (42, "Of the twelve rigs, seven are operating and five are not"),
    "ai_proposes_people_approve": (49, "AI proposes, people approve"),
    "no_self_approval": (112, "No one can approve their own proposal"),
    "server_stamps_requester": (112, "The server stamps who asked"),
    "ai_drafted_marked": (112, "Every AI-drafted proposal is marked as AI-drafted"),
    "sources_on_approval_screen": (112, "its source records are shown on the approval screen"),
    "hours_by_person_and_tier": (125, "records status and hours by person and by rate tier"),
    "billable_hours_summary": (125, "produces billable-hours summaries"),
    "fingerprint_12": (134, "12 characters minimum"),
    "fingerprint_60_bits": (134, "(60 bits)"),
    "fingerprint_10_is_50_bits": (134, "At 10 characters (50 bits)"),
    "gpu_rate": (134, "about 21 GH/s for SHA-256 on one RTX 4090"),
    "build_logged": (132, "The app build that signed each report is logged"),
    "company_man_signs": (59, "signed by the company man"),
    "gate_daily_reports": (153, "daily reports done in the system for the last four weeks in a row"),
    "gate_offline": (153, "seven days offline with no loss"),
    "gate_fleet_reports": (153, "fleet reports showing all 12 rigs"),
    "waves": (81, "3 + 4 + 4 = 11 rigs"),
    "wave1_mix": (92, "Wave 1 has two operating rigs and one non-operating rig"),
}
