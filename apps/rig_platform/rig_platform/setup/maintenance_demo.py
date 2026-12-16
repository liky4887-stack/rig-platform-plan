"""Disposable ERPNext fixture for the integration tests and CI screenshots. Never used by the workflow."""
import frappe
from frappe.utils import nowdate

from rig_platform.logic.permissions import APPROVER, COMPANY_MAN
from rig_platform.setup.demo import COMPANY_MAN as DEMO_REQUESTER, PASSWORD
from rig_platform.setup.install import ensure_roles

DEMO_APPROVER = "ci.maintenance.approver@test.example.com"
DEMO_DUAL = "ci.maintenance.dual@test.example.com"


def _ensure(doctype, filters, **values):
    existing = frappe.db.get_value(doctype, filters, "name")
    if existing:
        return frappe.get_doc(doctype, existing)
    return frappe.get_doc({"doctype": doctype, **values}).insert()


def _user(email, *roles):
    user = _ensure("User", email, email=email, first_name="CI Maintenance", enabled=1, send_welcome_email=0,
                   new_password=PASSWORD, language="ar")
    user.add_roles(*roles)


def seed_maintenance(rig="DEMO-1", suffix="MVP"):
    if not frappe.conf.get("allow_tests"):
        frappe.throw("The maintenance fixture may run only on a test site.")
    if frappe.session.user != "Administrator":
        frappe.throw("The maintenance fixture requires the administrator of the disposable site.")
    ensure_roles()
    _user(DEMO_REQUESTER, COMPANY_MAN)
    _user(DEMO_APPROVER, APPROVER)
    _user(DEMO_DUAL, COMPANY_MAN, APPROVER)

    today = nowdate()
    year = today[:4]
    if not frappe.db.exists("Fiscal Year", {"year_start_date": ["<=", today], "year_end_date": [">=", today]}):
        _ensure("Fiscal Year", year, year=year, year_start_date=f"{year}-01-01", year_end_date=f"{year}-12-31")
    _ensure("Warehouse Type", "Transit", name="Transit")
    for purpose in ("Material Receipt", "Material Issue"):
        _ensure("Stock Entry Type", purpose, name=purpose, purpose=purpose, is_standard=1)
    company_label = "Rig Maintenance Test Company"
    company = _ensure("Company", company_label, company_name=company_label, abbr="RMC",
                      default_currency=frappe.db.get_default("currency") or "USD", country="United States",
                      create_chart_of_accounts_based_on="Standard Template", chart_of_accounts="Standard",
                      enable_perpetual_inventory=1)
    warehouse = frappe.db.get_value("Warehouse", {"company": company.name, "warehouse_name": "Stores", "is_group": 0}, "name")
    asset_account = frappe.db.get_value("Account", {"company": company.name, "is_group": 0, "account_type": "Fixed Asset"}, "name")
    group = _ensure("Item Group", "All Item Groups", item_group_name="All Item Groups", is_group=1)
    parts = _ensure("Item Group", "Rig Maintenance Test Items", item_group_name="Rig Maintenance Test Items", is_group=0, parent_item_group=group.name)
    uom = _ensure("UOM", "Nos", uom_name="Nos", must_be_whole_number=1)
    category = _ensure("Asset Category", "Rig Maintenance Test Assets", asset_category_name="Rig Maintenance Test Assets",
                       non_depreciable_category=1, accounts=[{"company_name": company.name, "fixed_asset_account": asset_account}])
    location = _ensure("Location", "Rig Maintenance Test Yard", location_name="Rig Maintenance Test Yard")
    asset_sku = _ensure("Item", "CI-RIG-PUMP", item_code="CI-RIG-PUMP", item_name="CI Rig Pump", item_group=parts.name,
                        stock_uom=uom.name, is_stock_item=0, is_fixed_asset=1, asset_category=category.name)
    rig_doc = _ensure("Rig", rig, rig_name=rig, current_status="Operating")
    rig_doc.update({"maintenance_company": company.name, "maintenance_warehouse": warehouse,
                    "maintenance_expense_account": company.default_expense_account, "maintenance_cost_center": company.cost_center})
    rig_doc.save()
    equipment = f"CI pump {suffix}"
    asset = _ensure("Asset", {"asset_name": equipment, "company": company.name}, asset_name=equipment, item_code=asset_sku.name,
                    asset_category=category.name, company=company.name, location=location.name, asset_owner="Company",
                    asset_type="Existing Asset", asset_quantity=1, calculate_depreciation=0, purchase_date=today,
                    available_for_use_date=today, net_purchase_amount=1000, purchase_amount=1000)
    if asset.docstatus == 0:
        asset.submit()
    rule = _ensure("Maintenance Rule", {"rig": rig, "equipment": equipment}, rig=rig, equipment=equipment,
                   asset=asset.name, interval_hours=100, last_service_date=today)
    report = _ensure("Daily Report", {"rig": rig, "report_date": today, "tour": "Tour 1"},
                     rig=rig, report_date=today, tour="Tour 1", tour_start=f"{today} 00:00:00", tour_end=f"{today} 12:00:00",
                     hours_contractor_dp=2, signed_by=DEMO_REQUESTER, app_build="maintenance-ci",
                     activities=[{"start_time": f"{today} 00:00:00", "end_time": f"{today} 02:00:00", "operation_code": 2}])
    if report.docstatus == 0:
        report.submit()

    part_code = f"CI-MAINT-FILTER-{suffix}"
    item = _ensure("Item", part_code, item_code=part_code, item_name="CI maintenance filter", item_group=parts.name,
                   stock_uom=uom.name, is_stock_item=1, valuation_rate=25)
    if not frappe.db.exists("Bin", {"warehouse": warehouse, "item_code": item.name}):
        receipt = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "purpose": "Material Receipt",
                                  "company": company.name, "items": [{"item_code": item.name, "t_warehouse": warehouse, "qty": 5,
                                  "basic_rate": 25, "set_basic_rate_manually": 1, "expense_account": company.default_expense_account,
                                  "cost_center": company.cost_center}]})
        receipt.insert()
        receipt.submit()
    return {"rig": rig, "maintenance_rule": str(rule.name), "daily_report": str(report.name),
            "activity_ref": report.activities[0].name, "item": item.name}
