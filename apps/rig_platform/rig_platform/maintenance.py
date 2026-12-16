"""One parts-consumption cycle: signed rig work -> human-approved ERPNext posting -> optional exact return.

ERPNext owns stock valuation and both ledgers. Every write in an action shares Frappe's request transaction;
exceptions must propagate (no partial commits). Only these POST methods can write the custom records.
"""
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from secrets import compare_digest
from uuid import UUID

import erpnext
import frappe
from erpnext.stock.stock_ledger import is_negative_stock_allowed
from frappe import _
from frappe.utils import flt, getdate, now_datetime

from rig_platform.logic.permissions import ADMIN, APPROVER, COMPANY_MAN, VIEWER
from rig_platform.maintenance_record import WORKFLOW_WRITE

ORDER = "Rig Maintenance Order"
REVERSAL = "Rig Maintenance Reversal"
ORDER_FIELDS = ("name", "rig", "maintenance_rule", "asset", "daily_report", "activity_ref", "item", "quantity", "stock_uom",
                "work_summary", "owner", "docstatus", "approval_user", "approved_at", "stock_entry", "posted_cost",
                "currency", "warehouse", "expense_account", "cost_center")
CONFIG = ("company", "warehouse", "expense_account", "cost_center")


def _authorized(*allowed):
    user = frappe.session.user
    if user == "Guest" or not set(allowed).intersection(frappe.get_roles(user)):
        frappe.throw(_("You do not have access to this maintenance action."), frappe.PermissionError)
    return user


def _approval_actor():
    user = _authorized(APPROVER)
    # POST from the signed-in rig UI only. No API-key, OAuth, background or shell approval route.
    request = getattr(frappe.local, "request", None)
    if request is None and frappe.in_test:
        return user  # direct domain calls in the real-site integration tests
    # LoginManager established the session before Frappe processes optional API/OAuth headers.
    # Match that actual session to the resolved actor rather than re-parsing raw cookies.
    login = getattr(frappe.local, "login_manager", None)
    csrf = frappe.session.data.csrf_token
    if (request is None or request.method != "POST" or getattr(login, "user", None) != user or
            not csrf or not compare_digest(request.headers.get("X-Frappe-CSRF-Token", ""), csrf)):
        frappe.throw(_("Approve or reverse using your signed-in rig platform session."), frappe.PermissionError)
    return user


def _rig(name, *, locked=False):
    doc = frappe.get_doc("Rig", name, for_update=locked)
    doc.check_permission("read")
    return doc


def _config(rig):
    return {key: rig.get(f"maintenance_{key}") for key in CONFIG}


def _masters(config):
    if not all(config.values()):
        frappe.throw(_("Configure the rig's maintenance company, warehouse, expense account and cost center first."))
    company = config["company"]
    warehouse = frappe.get_doc("Warehouse", config["warehouse"])
    expense = frappe.get_doc("Account", config["expense_account"])
    cost = frappe.get_doc("Cost Center", config["cost_center"])
    if (warehouse.company != company or warehouse.is_group or warehouse.disabled or
            warehouse.warehouse_type == "Transit" or warehouse.is_rejected_warehouse or
            expense.company != company or expense.is_group or expense.disabled or expense.root_type != "Expense" or
            cost.company != company or cost.is_group or cost.disabled):
        frappe.throw(_("Use an active operational warehouse, expense account and cost center in the rig's company. Transit and rejected stock cannot be issued."))
    if not erpnext.is_perpetual_inventory_enabled(company):
        frappe.throw(_("Perpetual inventory must be enabled for the maintenance company."))
    return frappe.db.get_value("Company", company, "default_currency")


def _whole_quantity(value):
    try:
        number = Decimal(str(value))
        if number.is_finite() and 1 <= number <= 1_000_000 and number == number.to_integral_value():
            return int(number)
    except (InvalidOperation, TypeError, ValueError):
        pass
    frappe.throw(_("Quantity must be a positive whole number in the stock unit."))


def _item(name):
    item = frappe.get_doc("Item", name)
    if (not item.is_stock_item or item.disabled or item.has_batch_no or item.has_serial_no or
            is_negative_stock_allowed(item_code=item.name)):
        frappe.throw(_("Use an active stock item without serial or batch tracking, with negative stock disabled."))
    return item


def _evidence(rig_name, maintenance_rule, daily_report, activity_ref, company, *, locked=False):
    rule = frappe.get_doc("Maintenance Rule", maintenance_rule, for_update=locked)
    rule.check_permission("read")
    report = frappe.get_doc("Daily Report", daily_report, for_update=locked)
    report.check_permission("read")
    if rule.rig != rig_name or report.rig != rig_name or report.docstatus != 1 or getdate(report.report_date) > getdate():
        frappe.throw(_("Select a maintenance rule and a signed, non-future daily report for this rig."))
    if not any(row.name == activity_ref for row in report.activities):
        frappe.throw(_("Select an activity from the signed daily report."))
    if not rule.asset:
        frappe.throw(_("Link this maintenance rule to an ERPNext asset first."))
    asset = frappe.get_doc("Asset", rule.asset)
    if asset.company != company or asset.docstatus != 1 or asset.status in {"Sold", "Scrapped", "Capitalized"}:
        frappe.throw(_("Select a maintenance rule linked to a submitted, serviceable asset in the rig's company."))
    return asset.name


def _required_text(text, label):
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 1000:
        frappe.throw(_("{0} is required (1 to 1000 characters).").format(label))
    return text.strip()


def _record(doc, *, locked=False):
    result = {key: doc.get(key) for key in ORDER_FIELDS}
    if doc.docstatus == 1:
        result["reversal"] = frappe.db.get_value(
            REVERSAL, {"maintenance_order": doc.name, "docstatus": 1},
            ["name", "owner", "creation", "reason", "stock_entry", "reversed_cost"], as_dict=True, for_update=locked,
        )
    return result


@frappe.whitelist(methods=["GET"])
def rig_orders(rig: str):
    user = _authorized(COMPANY_MAN, APPROVER, VIEWER, ADMIN)
    config = _config(_rig(rig))
    roles = frappe.get_roles(user)
    can_request = COMPANY_MAN in roles or ADMIN in roles
    can_post = APPROVER in roles  # System Manager alone is not operational approval authority.
    # Get the token from the same authenticated session as the orders, rather than relying on
    # a custom HTML template context. The Frappe login manager excludes token-only callers.
    login = getattr(frappe.local, "login_manager", None)
    csrf_token = frappe.sessions.get_csrf_token() if getattr(login, "user", None) == user else None
    rows = frappe.get_list(ORDER, filters={"rig": rig}, fields=list(ORDER_FIELDS), order_by="creation desc", limit_page_length=50)
    orders = [row | {"reversal": None} for row in rows]
    names = [row["name"] for row in orders if row["docstatus"] == 1]
    if names:
        reversals = frappe.get_list(REVERSAL, filters={"rig": rig, "maintenance_order": ["in", names], "docstatus": 1},
                                    fields=["name", "maintenance_order", "owner", "creation", "reason", "stock_entry", "reversed_cost"], limit_page_length=50)
        by_order = {row.maintenance_order: row for row in reversals}
        for row in orders:
            row["reversal"] = by_order.get(row["name"])
    ready = all(config.values())
    rules = reports = []
    if can_request and ready:
        rules = frappe.get_list("Maintenance Rule", filters={"rig": rig, "asset": ["is", "set"]}, fields=["name", "equipment", "asset"],
                                order_by="equipment asc", limit_page_length=100)
        reports = frappe.get_list("Daily Report", filters={"rig": rig, "docstatus": 1, "report_date": ["<=", getdate()]},
                                  fields=["name", "report_date", "tour"], order_by="report_date desc", limit_page_length=50)
        if reports:
            activities = frappe.get_all("Daily Report Activity", filters={"parenttype": "Daily Report", "parentfield": "activities",
                                                                          "parent": ["in", [str(report.name) for report in reports]]},
                                        fields=["name", "parent", "idx", "operation_code", "start_time", "end_time"], order_by="idx asc")
            by_report = {}
            for activity in activities:
                by_report.setdefault(str(activity.pop("parent")), []).append(activity)
            for report in reports:
                report["activities"] = by_report.get(str(report.name), [])
    return {"user": user, "can_request": can_request, "can_post": can_post, "configured": ready,
            "warehouse": config["warehouse"], "rules": rules, "reports": reports, "orders": orders, "csrf_token": csrf_token}


@frappe.whitelist(methods=["POST"])
def request_parts(rig: str, maintenance_rule: str, daily_report: str, activity_ref: str, item: str, quantity: str, work_summary: str, request_id: str):
    actor = _authorized(COMPANY_MAN, ADMIN)
    try:
        key = "MWO-" + sha256((actor + ":" + UUID(request_id).hex).encode()).hexdigest()[:24]
    except (ValueError, AttributeError):
        frappe.throw(_("Invalid maintenance request key. Reload the form and try again."))
    rig_doc = _rig(rig)
    whole = _whole_quantity(quantity)
    work = _required_text(work_summary, _("Work performed"))
    if frappe.db.exists(ORDER, key):
        existing = frappe.get_doc(ORDER, key)
        existing.check_permission("read")
        if (existing.rig, existing.maintenance_rule, existing.daily_report, existing.activity_ref, existing.item, existing.quantity, existing.work_summary) != (
                rig, maintenance_rule, daily_report, activity_ref, item, whole, work):
            frappe.throw(_("That request key is already in use for a different work order."))
        return _record(existing)
    config = _config(rig_doc)
    currency = _masters(config)
    asset = _evidence(rig, maintenance_rule, daily_report, activity_ref, config["company"])
    sku = _item(item)
    doc = frappe.get_doc({"doctype": ORDER, "request_key": key, "rig": rig, "maintenance_rule": maintenance_rule,
                          "daily_report": daily_report, "activity_ref": activity_ref, "asset": asset, "item": sku.name, "quantity": whole,
                          "stock_uom": sku.stock_uom, "work_summary": work, "currency": currency, **config})
    doc.flags.maintenance_write = WORKFLOW_WRITE
    doc.insert(ignore_permissions=True)
    return _record(doc)


def _locked_order(name):
    doc = frappe.get_doc(ORDER, name, for_update=True)
    doc.check_permission("read")
    _rig(doc.rig)
    if doc.owner == frappe.session.user:
        frappe.throw(_("A different rig approver must act on this maintenance order."), frappe.PermissionError)
    return doc


def _stock_entry(order, basic_rate=None):
    returning = basic_rate is not None
    purpose = "Material Receipt" if returning else "Material Issue"
    row = {"item_code": order.item, "qty": order.quantity, "uom": order.stock_uom, "stock_uom": order.stock_uom,
           "conversion_factor": 1, "expense_account": order.expense_account, "cost_center": order.cost_center,
           "t_warehouse" if returning else "s_warehouse": order.warehouse}
    if returning:
        row.update(set_basic_rate_manually=1, basic_rate=float(basic_rate))
    native_types = frappe.get_all("Stock Entry Type", filters={"purpose": purpose, "is_standard": 1},
                                  pluck="name", limit_page_length=2)
    if len(native_types) != 1:
        frappe.throw(_("Configure the standard ERPNext stock entry type for {0} before posting.").format(_(purpose)))
    doc = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": native_types[0], "purpose": purpose, "company": order.company,
                          "remarks": f"Rig maintenance {order.name}", "items": [row]})
    # Narrow service write: all fields come from the locked, validated work order, never from the HTTP POST body.
    doc.insert(ignore_permissions=True)
    doc.submit()
    return doc.name


def _number(value):
    return Decimal(str(value or 0))


def _ledger(order, voucher, direction):
    """Return current signed SLE value and GL totals by account, rejecting a partial or wrongly dimensioned post."""
    filters = {"voucher_type": "Stock Entry", "voucher_no": voucher, "is_cancelled": 0}
    stock = frappe.get_all("Stock Ledger Entry", filters=filters,
                           fields=["item_code", "warehouse", "actual_qty", "stock_value_difference"], limit_page_length=3)
    if (len(stock) != 1 or stock[0].item_code != order.item or stock[0].warehouse != order.warehouse or
            _number(stock[0].actual_qty) != direction * order.quantity):
        frappe.throw(_("The stock ledger did not show the requested movement. Nothing was posted."))
    value = _number(stock[0].stock_value_difference)
    entries = frappe.get_all("GL Entry", filters=filters, fields=["account", "company", "cost_center", "debit", "credit"])
    totals = {}
    for entry in entries:
        if entry.company != order.company or (entry.account == order.expense_account and entry.cost_center != order.cost_center):
            frappe.throw(_("The finance posting does not match the rig's company and cost center."))
        totals[entry.account] = totals.get(entry.account, Decimal(0)) + _number(entry.debit) - _number(entry.credit)
    # GL is currency-rounded; reconciliation needs to use the ERPNext company currency precision, not a hardcoded cent.
    precision = frappe.get_precision("GL Entry", "debit_in_account_currency")
    expected_expense = _number(flt(-value, precision))
    if (direction * value <= 0 or not expected_expense or len(totals) != 2 or sum(totals.values()) != 0 or
            totals.get(order.expense_account) != expected_expense):
        frappe.throw(_("The stock value and balanced financial posting did not reconcile. Nothing was posted."))
    return value, totals


@frappe.whitelist(methods=["POST"])
def approve_parts(name: str):
    actor = _approval_actor()
    order = _locked_order(name)
    if order.docstatus == 1:
        return _record(order, locked=True)  # Repeat clicks never post twice.
    config = _config(_rig(order.rig, locked=True))
    if any(order.get(key) != value for key, value in config.items()) or _masters(config) != order.currency:
        frappe.throw(_("The rig's posting setup changed. Create a new maintenance order under the current setup."))
    if (_evidence(order.rig, order.maintenance_rule, order.daily_report, order.activity_ref, order.company, locked=True) != order.asset or
            _item(order.item).stock_uom != order.stock_uom):
        frappe.throw(_("The asset or stock unit changed. Create a new maintenance order before posting."))
    order.stock_entry = _stock_entry(order)
    _, totals = _ledger(order, order.stock_entry, -1)
    order.posted_cost = float(totals[order.expense_account])
    order.approval_user = actor
    order.approved_at = now_datetime()
    order.flags.maintenance_write = WORKFLOW_WRITE
    order.flags.ignore_permissions = True
    order.submit()
    return _record(order)


@frappe.whitelist(methods=["POST"])
def reverse_parts(name: str, reason: str):
    _approval_actor()
    order = _locked_order(name)
    if order.docstatus != 1:
        frappe.throw(_("Only a posted maintenance order can be reversed."))
    if frappe.db.get_value(REVERSAL, {"maintenance_order": order.name}, "name", for_update=True):
        return _record(order, locked=True)
    reason = _required_text(reason, _("Reversal reason"))
    if (_masters({key: order.get(key) for key in CONFIG}) != order.currency or
            _item(order.item).stock_uom != order.stock_uom):
        frappe.throw(_("The original company currency or stock unit has changed. Ask Finance to reconcile this voucher."))
    original_value, original_totals = _ledger(order, order.stock_entry, -1)
    voucher = _stock_entry(order, -original_value / order.quantity)
    return_value, return_totals = _ledger(order, voucher, 1)
    if return_value != -original_value or return_totals != {account: -amount for account, amount in original_totals.items()}:
        frappe.throw(_("The return does not exactly offset the original stock and finance posting. Nothing was reversed."))
    reversal = frappe.get_doc({"doctype": REVERSAL, "maintenance_order": order.name, "rig": order.rig, "reason": reason,
                               "stock_entry": voucher, "currency": order.currency,
                               "reversed_cost": float(-return_totals[order.expense_account])})
    reversal.flags.maintenance_write = WORKFLOW_WRITE
    reversal.insert(ignore_permissions=True)
    reversal.submit()
    return _record(order)
