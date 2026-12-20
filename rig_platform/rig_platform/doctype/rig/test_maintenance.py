"""Real MariaDB/Frappe/ERPNext tests. Fixture master data is disposable, but the ledgers are real."""
from contextlib import contextmanager
from unittest.mock import patch
from uuid import uuid4

import frappe
from erpnext.stock.stock_ledger import NegativeStockError
from frappe.tests import IntegrationTestCase

from rig_platform import maintenance as m
from rig_platform.setup.maintenance_demo import DEMO_APPROVER, DEMO_DUAL, DEMO_REQUESTER, seed_maintenance


@contextmanager
def as_user(user):
    original = frappe.session.user
    try:
        frappe.set_user(user)
        yield
    finally:
        frappe.set_user(original)


class TestMaintenanceCycle(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with as_user("Administrator"):
            cls.fixture = seed_maintenance("CI-MAINT-RIG", "INT")
            rig = frappe.get_doc("Rig", cls.fixture["rig"])
            cls.warehouse = rig.maintenance_warehouse
            cls.expense = rig.maintenance_expense_account
            cls.center = rig.maintenance_cost_center

    def _args(self, **changes):
        return {**self.fixture, "quantity": "2", "work_summary": "Replaced worn pump filters", "request_id": uuid4().hex, **changes}

    def _balance(self):
        return frappe.db.get_value("Bin", {"warehouse": self.warehouse, "item_code": self.fixture["item"]}, "actual_qty")

    def _request(self, user=DEMO_REQUESTER, **changes):
        with as_user(user):
            return m.request_parts(**self._args(**changes))

    def _assert_posting(self, voucher, quantity, expense):
        filters = {"voucher_type": "Stock Entry", "voucher_no": voucher, "is_cancelled": 0}
        rows = frappe.get_all("Stock Ledger Entry", filters=filters, fields=["actual_qty", "stock_value_difference", "warehouse", "item_code"])
        self.assertEqual([(x.actual_qty, x.stock_value_difference, x.warehouse, x.item_code) for x in rows],
                         [(quantity, -expense, self.warehouse, self.fixture["item"])])
        rows = frappe.get_all("GL Entry", filters=filters, fields=["account", "debit", "credit", "cost_center"])
        amounts = {x.account: x.debit - x.credit for x in rows}
        self.assertEqual(len(rows), 2)
        self.assertEqual(sum(amounts.values()), 0)
        self.assertEqual(amounts[self.expense], expense)
        self.assertEqual(next(x.cost_center for x in rows if x.account == self.expense), self.center)

    def test_issue_then_return_is_balanced_and_append_only(self):
        before = self._balance()
        args = self._args()
        with as_user(DEMO_REQUESTER):
            pending = m.request_parts(**args)
            self.assertEqual(m.request_parts(**args)["name"], pending["name"])
            with self.assertRaisesRegex(frappe.ValidationError, "already in use"):
                m.request_parts(**(args | {"quantity": "3"}))
        self.assertIsNone(pending["stock_entry"])
        self.assertEqual(self._balance(), before)
        with as_user(DEMO_APPROVER):
            approved = m.approve_parts(pending["name"])
            self.assertEqual(m.approve_parts(approved["name"])["stock_entry"], approved["stock_entry"])
        self.assertEqual(approved["approval_user"], DEMO_APPROVER)
        self.assertEqual(approved["posted_cost"], 50)
        self.assertEqual(self._balance(), before - 2)
        original = approved["stock_entry"]
        self._assert_posting(original, -2, 50)
        order_modified = frappe.db.get_value(m.ORDER, approved["name"], "modified")
        with as_user(DEMO_APPROVER):
            result = m.reverse_parts(approved["name"], "Unused filters were returned to the warehouse")
            again = m.reverse_parts(approved["name"], "This retry cannot create a new voucher")
        reversal = result["reversal"]
        self.assertEqual(reversal.stock_entry, again["reversal"].stock_entry)
        self.assertEqual(reversal.owner, DEMO_APPROVER)
        self.assertEqual(reversal.reversed_cost, 50)
        self.assertNotEqual(original, reversal.stock_entry)
        self.assertEqual(self._balance(), before)
        self.assertEqual(frappe.db.get_value(m.ORDER, approved["name"], "modified"), order_modified)
        self.assertEqual(frappe.db.get_value("Stock Entry", original, "docstatus"), 1)
        self._assert_posting(original, -2, 50)
        self._assert_posting(reversal.stock_entry, 2, -50)

    def test_human_roles_and_self_approval(self):
        pending = self._request(DEMO_DUAL)
        with as_user(DEMO_DUAL), self.assertRaises(frappe.PermissionError):
            m.approve_parts(pending["name"])
        with as_user(DEMO_REQUESTER), self.assertRaises(frappe.PermissionError):
            m.approve_parts(pending["name"])
        with as_user("Guest"), self.assertRaises(frappe.PermissionError):
            m.rig_orders(self.fixture["rig"])

    def test_order_options_include_the_child_of_the_signed_report(self):
        with as_user(DEMO_REQUESTER):
            result = m.rig_orders(self.fixture["rig"])
        report = next(x for x in result["reports"] if str(x.name) == self.fixture["daily_report"])
        self.assertEqual([row.name for row in report.activities], [self.fixture["activity_ref"]])

    def test_does_not_accept_wrong_report_activity_or_quantity(self):
        with as_user(DEMO_REQUESTER):
            for qty in ("0", "-1", "2.5", "NaN", "1000001"):
                with self.subTest(qty=qty), self.assertRaisesRegex(frappe.ValidationError, "positive whole"):
                    m.request_parts(**self._args(quantity=qty))
            with self.assertRaisesRegex(frappe.ValidationError, "activity from the signed"):
                m.request_parts(**self._args(activity_ref="wrong-record"))

    def test_generic_write_and_cancellation_are_denied(self):
        pending = self._request()
        order = frappe.get_doc(m.ORDER, pending["name"])
        order.work_summary = "attempt to change through direct document save"
        with self.assertRaises(frappe.PermissionError):
            order.save(ignore_permissions=True)
        with self.assertRaises(frappe.PermissionError):
            frappe.delete_doc(m.ORDER, order.name, ignore_permissions=True)
        with as_user(DEMO_APPROVER):
            approved = m.approve_parts(order.name)
        with self.assertRaises(frappe.PermissionError):
            frappe.get_doc(m.ORDER, order.name).cancel()
        with self.assertRaises(frappe.PermissionError):
            frappe.get_doc("Stock Entry", approved["stock_entry"]).cancel()
        self.assertEqual(frappe.db.get_value("Stock Entry", approved["stock_entry"], "docstatus"), 1)

    def test_insufficient_stock_leaves_pending_order_and_no_ledger_effect(self):
        before = self._balance()
        pending = self._request(quantity=str(int(before) + 1))
        frappe.db.savepoint("before_stock_rejection")
        with as_user(DEMO_APPROVER), self.assertRaises(NegativeStockError):
            m.approve_parts(pending["name"])
        frappe.db.rollback(save_point="before_stock_rejection")
        self.assertEqual(self._balance(), before)
        self.assertEqual(frappe.db.get_value(m.ORDER, pending["name"], "docstatus"), 0)
        self.assertFalse(frappe.db.exists("Stock Entry", {"remarks": f"Rig maintenance {pending['name']}"}))

    def test_reconciliation_failure_rolls_back_native_stock_and_finance_together(self):
        before = self._balance()
        pending = self._request(quantity="1")
        frappe.db.savepoint("before_reconciliation_error")
        voucher = []

        def rejected(order, name, direction):
            self._assert_posting(name, -1, 25)
            voucher.append(name)
            raise frappe.ValidationError("test-controlled reconciliation failure")

        with as_user(DEMO_APPROVER), patch.object(m, "_ledger", side_effect=rejected):
            with self.assertRaisesRegex(frappe.ValidationError, "test-controlled"):
                m.approve_parts(pending["name"])
        frappe.db.rollback(save_point="before_reconciliation_error")  # same rollback boundary as a failed HTTP POST
        self.assertEqual(self._balance(), before)
        self.assertEqual(frappe.db.get_value(m.ORDER, pending["name"], "docstatus"), 0)
        self.assertFalse(frappe.db.exists("Stock Entry", voucher[0]))
        self.assertFalse(frappe.db.exists("Stock Ledger Entry", {"voucher_no": voucher[0]}))
        self.assertFalse(frappe.db.exists("GL Entry", {"voucher_no": voucher[0]}))
