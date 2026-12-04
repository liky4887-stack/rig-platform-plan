"""Arabic-first printable Daily Report (owner-added: exports, research item 12). A Frappe Print Format, so Print / PDF and the REST API work with it.
Created at install and after every migrate. Text is from our own labels, no IADC text."""
import frappe

NAME = "Rig Daily Report AR"

HTML = """
<div dir="rtl" style="font-family: 'Noto Naskh Arabic', 'Segoe UI', Tahoma, sans-serif; color:#1b2433">
  <h2 style="color:#e8604c; margin-bottom:2px">التقرير اليومي <span style="color:#17a398; font-size:14px">| Daily report</span></h2>
  <table style="width:100%; border-collapse:collapse; margin:10px 0" border="1" cellpadding="6">
    <tr><td>الحفار | Rig</td><td>{{ doc.rig }}</td><td>التاريخ | Date</td><td>{{ doc.report_date }}</td></tr>
    <tr><td>الوردية | Tour</td><td>{{ doc.tour }}</td><td>من - إلى | From - to</td><td dir="ltr">{{ doc.tour_start }} - {{ doc.tour_end }}</td></tr>
    <tr><td>ساعات العمل الكلية | Total daywork</td><td>{{ doc.total_daywork if doc.total_daywork is not none else "-" }}</td><td>الحالة | State</td><td>{{ "موقّع | Signed" if doc.docstatus == 1 else "مسودة | Draft" }}</td></tr>
  </table>
  <h3>الأنشطة | Activities</h3>
  <table style="width:100%; border-collapse:collapse" border="1" cellpadding="6">
    <tr><th>من</th><th>إلى</th><th>رمز العملية</th><th>ملاحظات</th></tr>
    {% for a in doc.activities %}<tr><td dir="ltr">{{ a.start_time }}</td><td dir="ltr">{{ a.end_time }}</td><td>{{ a.operation_code }}</td><td>{{ a.remarks or "" }}</td></tr>{% endfor %}
  </table>
  {% set photos = frappe.get_all("File", filters={"attached_to_doctype": "Daily Report", "attached_to_name": doc.name | string}, pluck="file_name") %}
  <p>الصور المرفقة | Attached photos: {{ photos | length }}{% if photos %} <span dir="ltr">({{ photos | join(", ") }})</span>{% endif %}</p>
  <p style="margin-top:14px">التوقيع | Signed by: {{ doc.signed_by or "-" }} &nbsp; بصمة | Fingerprint: <code dir="ltr">{{ doc.fingerprint or "-" }}</code></p>
</div>
"""


def ensure_print_formats():
    if frappe.db.exists("Print Format", NAME):
        doc = frappe.get_doc("Print Format", NAME)
        doc.html = HTML
        doc.save(ignore_permissions=True)
        return
    frappe.get_doc({"doctype": "Print Format", "name": NAME, "doc_type": "Daily Report", "module": "Rig Platform", "print_format_type": "Jinja", "custom_format": 1, "html": HTML, "standard": "No"}).insert(ignore_permissions=True)
