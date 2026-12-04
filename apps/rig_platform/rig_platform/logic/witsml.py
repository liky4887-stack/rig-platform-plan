"""WITSML log reader, pure and read-only (owner-added, research item 13). Reads a WITSML 1.x <log> document (stdlib XML) and summarizes each curve.
Structure used (schema pages: https://energistics.org/sites/default/files/schema/WITSML_v1.4.1.1_Data_Schema_with_Raster_v1.0/witsml_v1.4.1.1_data/doc/schema/cs_logData.html):
logData/mnemonicList, logData/unitList, logData/data (one comma separated row per <data>, one value per curve), optional nullValue, dataDelimiter.
It does NOT map curves to platform fields: which mnemonic is depth, hook load or hours depends on the owner's source and is OPEN (no sample file yet).
Safety: a document with a DOCTYPE or entity is refused (no entity expansion), size is capped, nothing is written anywhere."""
import xml.etree.ElementTree as ET

MAX_BYTES = 2_000_000
MAX_ROWS = 200_000


E_EMPTY = "empty"
E_TOO_BIG = "too_big"
E_DOCTYPE_REFUSED = "doctype_refused"
E_BAD_XML = "bad_xml"
E_NO_LOG = "no_log"
E_TOO_MANY_ROWS = "too_many_rows"


class WitsmlError(ValueError):
    """The message is a code the UI translates (wi.e.<code>)."""


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find(el, name):
    return [c for c in el.iter() if _local(c.tag) == name]


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def summarize(text: str) -> dict:
    raw = (text or "").strip()
    if not raw:
        raise WitsmlError(E_EMPTY)
    if len(raw.encode("utf-8")) > MAX_BYTES:
        raise WitsmlError(E_TOO_BIG)
    if "<!DOCTYPE" in raw.upper() or "<!ENTITY" in raw.upper():
        raise WitsmlError(E_DOCTYPE_REFUSED)
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        raise WitsmlError(E_BAD_XML)
    logs = _find(root, "log")
    if not logs:
        raise WitsmlError(E_NO_LOG)
    out = []
    for log in logs:
        name = next((c.text for c in log if _local(c.tag) == "name"), None)
        null_value = next((c.text for c in log if _local(c.tag) == "nullValue"), None)
        delim = next((c.text for c in log if _local(c.tag) == "dataDelimiter"), None) or ","
        curves, rows_total = None, 0
        for ld in [c for c in log if _local(c.tag) == "logData"]:
            ml = next((c.text for c in ld if _local(c.tag) == "mnemonicList"), None)
            ul = next((c.text for c in ld if _local(c.tag) == "unitList"), None)
            if not ml:
                continue
            mn = [m.strip() for m in ml.split(delim)]
            un = [u.strip() for u in (ul or "").split(delim)] if ul else []
            if curves is None:
                curves = [{"mnemonic": m, "unit": un[i] if i < len(un) else "", "count": 0, "numeric": 0, "min": None, "max": None, "last": None} for i, m in enumerate(mn)]
            for d in [c for c in ld if _local(c.tag) == "data"]:
                rows_total += 1
                if rows_total > MAX_ROWS:
                    raise WitsmlError(E_TOO_MANY_ROWS)
                for i, v in enumerate((d.text or "").split(delim)):
                    if i >= len(curves):
                        break
                    v = v.strip()
                    if v == "" or (null_value is not None and v == null_value.strip()):
                        continue
                    c = curves[i]
                    c["count"] += 1
                    n = _num(v)
                    if n is not None:
                        c["numeric"] += 1
                        c["min"] = n if c["min"] is None else min(c["min"], n)
                        c["max"] = n if c["max"] is None else max(c["max"], n)
                        c["last"] = n
        out.append({"name": name, "rows": rows_total, "curves": curves or []})
    return {"logs": out}


def apply_map(summary: dict, mapping: dict) -> list:
    """mapping: {platform_field: mnemonic}. For each platform field, the first log that has the curve gives min, max and last as written in the file.
    No unit conversion (the unit is shown as given). A field with no mapping or no matching curve is reported as not found, never guessed."""
    out = []
    for field, mn in mapping.items():
        hit = None
        for log in summary.get("logs", []):
            for c in log["curves"]:
                if c["mnemonic"].lower() == (mn or "").strip().lower() and c["numeric"]:
                    hit = c
                    break
            if hit:
                break
        out.append({"platform_field": field, "mnemonic": mn, "found": bool(hit), "unit": hit["unit"] if hit else None,
                    "min": hit["min"] if hit else None, "max": hit["max"] if hit else None, "last": hit["last"] if hit else None})
    return out
