"""Exports, pure (owner-added, research item 12): CSV, an IADC DDR Plus style XML draft, and the weekly management pack HTML.

CSV: UTF-8 with BOM (Excel opens Arabic correctly). Cells starting with = + - @ get a leading apostrophe so a spreadsheet cannot run them as formulas.
XML: follows the activity mapping of the IADC DDR Plus XML Guide v1.0 DRAFT (section 4.14): iadcDdrPlus/tourReport/activity/{dTimStart,dTimEnd,duration,
iadcOpsCode,iadcActivityCode,iadcSubActivityCode,iadcEquipCode,iadcSubEquipCode,remark}. The guide gives no value for the codes below operation level,
so they are written as 0 (its own example shows 0). NOT validated against the IADC XSD (the schema download is behind a form: OPEN).
Well, wellbore and uid values are OPEN, so they are left out. It is a draft for the owner to check, not a file to send to a client.
Pack: the weekly roll-up as printable HTML (PDF through Frappe in api.py). Email delivery is OPEN."""
import csv
import datetime as dt
import io
from xml.sax.saxutils import escape

ALERT_LABELS = {
 "missing_reports": {
  "ar": "تقارير يومية ناقصة (حفار عامل، ثلاث ورديات)",
  "en": "Missing daily reports (operating rig, three tours)"
 },
 "draft_aging": {
  "ar": "مسودات غير موقعة قديمة",
  "en": "Old unsigned drafts"
 },
 "proposals_pending": {
  "ar": "اقتراحات بانتظار قرار بشري",
  "en": "Proposals waiting for a human decision"
 },
 "items_overdue": {
  "ar": "قرارات وإجراءات متأخرة",
  "en": "Overdue decisions and actions"
 },
 "billing_unpriced": {
  "ar": "صفوف فوترة بلا سعر",
  "en": "Billing rows without a rate"
 },
 "dq_rig_count": {
  "ar": "عدد الحفارات لا يساوي المتوقع",
  "en": "Rig count differs from the expected number"
 },
 "dq_fingerprint": {
  "ar": "تقرير موقّع بلا بصمة صالحة",
  "en": "Signed report without a valid fingerprint"
 },
 "dq_hours_not_operating": {
  "ar": "ساعات مسجلة على حفار غير عامل",
  "en": "Hours recorded on a rig that is not operating"
 },
 "certs_expired": {
  "ar": "شهادات طاقم منتهية",
  "en": "Expired crew certificates"
 },
 "certs_expiring": {
  "ar": "شهادات تنتهي خلال 30 يومًا",
  "en": "Certificates expiring within 30 days"
 },
 "maintenance_due": {
  "ar": "صيانة مستحقة بالساعات",
  "en": "Maintenance due by hours"
 },
 "spares_low": {
  "ar": "قطع غيار تحت حد إعادة الطلب",
  "en": "Spare parts at or under reorder level"
 },
 "hse_lost_time": {
  "ar": "حوادث وقت ضائع في الفترة",
  "en": "Lost-time incidents in the period"
 },
 "hse_open_old": {
  "ar": "حوادث مفتوحة منذ أكثر من 7 أيام",
  "en": "Incidents open for more than 7 days"
 },
 "repeat_failure": {
  "ar": "عطل متكرر لنفس المعدة (3 خلال 90 يومًا)",
  "en": "Repeat failure of the same equipment (3 in 90 days)"
 }
}
NS_WITSML = "http://www.witsml.org/schemas/1series"
NS_IADC = "http://www.iadc.org/schemas"
FORMULA_START = ("=", "+", "-", "@")
TABLE = '<table border="1" cellpadding="5" style="width:100%;border-collapse:collapse">'
SEV = {"high": "عالية | High", "medium": "متوسطة | Medium", "info": "معلومة | Info"}


def _cell(v):
    s = "" if v is None else str(v)
    return "'" + s if s.startswith(FORMULA_START) else s


def to_csv(columns, rows) -> str:
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\r\n")
    w.writerow(columns)
    for r in rows:
        w.writerow([_cell(r.get(c)) for c in columns])
    return "\ufeff" + out.getvalue()


def _dt(v):
    return dt.datetime.fromisoformat(v) if isinstance(v, str) else v


def _iso(v):
    return _dt(v).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def ddr_xml(report: dict) -> str:
    """One signed daily report (one tour) as DDR Plus style XML. Times get a Z suffix as written (INFERENCE: the site time zone is not recorded)."""
    acts = []
    for a in report.get("activities", []):
        s, e = _dt(a["start_time"]), _dt(a["end_time"])
        hrs = round((e - s).total_seconds() / 3600, 4)
        acts.append(
            "    <activity>\n"
            f"      <dTimStart>{_iso(s)}</dTimStart>\n      <dTimEnd>{_iso(e)}</dTimEnd>\n      <duration>{hrs}</duration>\n"
            f"      <iadcOpsCode>{int(a['operation_code'])}</iadcOpsCode>\n      <iadcActivityCode>0</iadcActivityCode>\n      <iadcSubActivityCode>0</iadcSubActivityCode>\n"
            "      <iadcEquipCode>0</iadcEquipCode>\n      <iadcSubEquipCode>0</iadcSubEquipCode>\n"
            f"      <remark>{escape(a.get('remarks') or '')}</remark>\n    </activity>\n")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            "<!-- DRAFT mapping per IADC DDR Plus XML Guide v1.0 (draft), section 4.14. Not validated against the XSD. Not for sending. -->\n"
            f'<iadcDdrPlus xmlns="{NS_WITSML}" xmlns:iadc="{NS_IADC}" version="1.0.0.0">\n'
            f"  <dTim>{escape(str(report.get('report_date')))}</dTim>\n"
            f"  <tourReport>\n    <tourName>{escape(str(report.get('tour')))}</tourName>\n    <rigName>{escape(str(report.get('rig')))}</rigName>\n"
            + "".join(acts) + "  </tourReport>\n</iadcDdrPlus>\n")


def _row(*cells):
    return "<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in cells) + "</tr>"


def pack_html(s: dict) -> str:
    """Weekly management pack, Arabic first with English beside it. Facts only from the stored roll-up summary."""
    def lab(code):
        x = ALERT_LABELS.get(code)
        return f"{x['ar']} | {x['en']}" if x else code

    alerts = "".join(_row(lab(a["code"]), a["count"], SEV.get(a["severity"], a["severity"])) for a in s.get("alerts", [])) or _row("لا تنبيهات | No alerts", "", "")
    hours = "".join(_row(k, v) for k, v in (s.get("hours_per_rig") or {}).items()) or _row("لا ساعات | No hours", "")
    mix = "".join(_row(k, v) for k, v in (s.get("status_mix") or {}).items())
    b = s.get("billing") or {}
    amount = "غير محسوب | not computed" if not b.get("amount_complete") else b.get("total_amount")
    return (
        '<div dir="rtl" style="font-family:\'Noto Naskh Arabic\',Tahoma,sans-serif;color:#1b2433">'
        '<h2 style="color:#e8604c">الحزمة الأسبوعية للإدارة <span style="color:#17a398;font-size:14px">| Weekly management pack</span></h2>'
        f'<p>الفترة | Period: <span dir="ltr">{escape(str(s.get("period_start")))} - {escape(str(s.get("period_end")))}</span></p>'
        f'<p style="font-size:12px">{escape(str(s.get("boundary", "")))}</p>'
        f"<h3>التنبيهات | Alerts</h3>{TABLE}{alerts}</table>"
        f"<h3>ساعات حسب الحفار | Hours per rig</h3>{TABLE}{hours}</table>"
        f"<h3>حالات الحفارات | Rig status</h3>{TABLE}{mix}</table>"
        f'<h3>الفوترة | Billing</h3><p>ساعات | Hours: {escape(str(b.get("total_hours")))} &nbsp; المبلغ | Amount: {escape(str(amount))} &nbsp; صفوف بلا سعر | Rows without rate: {escape(str(b.get("rows_without_rate")))}</p>'
        f'<p style="font-size:12px">البيانات كما هي في الموقع | Data is whatever the site holds. {escape(str(s.get("as_of")))}</p></div>')


def pack_recipients(users):
    """Enabled users with a real email address, sorted, no duplicates."""
    return sorted({u["email"] for u in users if u.get("email") and u.get("enabled", 1) and "@" in u["email"]})
