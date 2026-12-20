"""Shared readers for the owner-added modules (used by api.py and jobs.py). Read-only."""
import frappe


def code_map():
    return {int(r["code"]): r["activity_class"] for r in frappe.get_all("Code Class", fields=["code", "activity_class"], limit_page_length=0)}


def npt_inputs():
    """Activity hours from SIGNED daily reports only (INFERENCE: drafts are not final)."""
    reports = {str(r["name"]): r["rig"] for r in frappe.get_all("Daily Report", filters={"docstatus": 1}, fields=["name", "rig"], limit_page_length=0)}
    if not reports:
        return []
    rows = frappe.get_all("Daily Report Activity", filters={"parent": ["in", list(reports)], "parenttype": "Daily Report"}, fields=["parent", "start_time", "end_time", "operation_code"], limit_page_length=0)
    out = []
    for r in rows:
        hours = (frappe.utils.get_datetime(r["end_time"]) - frappe.utils.get_datetime(r["start_time"])).total_seconds() / 3600
        out.append({"rig": reports[r["parent"]], "code": r["operation_code"], "hours": hours})
    return out


def spares():
    rows = frappe.get_all("Spare Part", fields=["name as part_code", "part_name", "rig", "on_hand", "reorder_level", "unit_cost", "item_code"], limit_page_length=0)
    for r in rows:
        if r.get("item_code"):  # ERPNext stock is the source when an Item is linked (UNMEASURED on a real site until a stock entry exists)
            qty = frappe.db.sql("select coalesce(sum(actual_qty), 0) from `tabBin` where item_code=%s", r["item_code"])[0][0]
            r["on_hand"] = float(qty)
    return rows


def maintenance_rules():
    from rig_platform.logic.meter import measured_hours

    rules = frappe.get_all("Maintenance Rule", fields=["name", "rig", "equipment", "interval_hours", "last_service_date", "asset", "use_equipment_meter"], limit_page_length=0)
    for r in rules:
        r["asset_name"] = frappe.db.get_value("Asset", r["asset"], "asset_name") if r.get("asset") else None
        if r["use_equipment_meter"]:
            readings = {"maintenance_rule": r["name"], "rig": r["rig"], "asset": r["asset"]}
            latest_day, latest_hours = frappe.db.get_value(
                "Rig Meter Reading", {**readings, "reading_date": [">=", r["last_service_date"]]},
                ["reading_date", "meter_hours"], order_by="reading_date desc",
            ) or (None, None)
            baseline = frappe.db.get_value("Rig Meter Reading", {**readings, "reading_date": r["last_service_date"]}, "meter_hours")
            r["hours_since"] = measured_hours(baseline, latest_hours)
            r["hours_source"] = "equipment_meter"
            r["latest_reading_date"] = latest_day
        else:
            reps = frappe.get_all("Daily Report", filters={"docstatus": 1, "rig": r["rig"], "report_date": [">", r["last_service_date"]]}, fields=["total_daywork"], limit_page_length=0)
            r["hours_since"] = round(sum(float(x["total_daywork"] or 0) for x in reps), 2)
            r["hours_source"] = "signed_shift_proxy"
    return rules


def certificates():
    return frappe.get_all("Crew Certificate", fields=["name", "person_name", "certificate_kind", "certificate_number", "expiry_date", "rig"], limit_page_length=0)


def incidents():
    return frappe.get_all("HSE Incident", fields=["name", "incident_date", "rig", "incident_kind", "lost_days", "description", "incident_status"], limit_page_length=0)


def repairs():
    return frappe.get_all("Repair Log", fields=["name", "repair_date", "rig", "equipment", "downtime_hours", "repair_cost", "part_code"], limit_page_length=0)
