"""System health checks, pure. Owner-added (roadmap C1). Thresholds are mine (INFERENCE): daily roll-up warn after 36 h and bad after 72 h,
weekly warn after 9 days, backup warn after 48 h. Status: ok, warn, bad, unknown ("unknown" means the source is not available, never a guess)."""

DAILY_WARN_H, DAILY_BAD_H, WEEKLY_WARN_H, BACKUP_WARN_H = 36, 72, 9 * 24, 48


def _age(code, hours, warn, bad=None):
    if hours is None:
        return {"code": code, "status": "warn", "value": None}
    st = "bad" if bad is not None and hours > bad else "warn" if hours > warn else "ok"
    return {"code": code, "status": st, "value": round(hours, 1)}


def evaluate(i: dict) -> list:
    checks = []
    sch = i.get("scheduler_inactive")
    checks.append({"code": "scheduler", "status": "unknown" if sch is None else "bad" if sch else "ok", "value": None})
    checks.append(_age("daily_rollup", i.get("daily_age_h"), DAILY_WARN_H, DAILY_BAD_H))
    checks.append(_age("weekly_rollup", i.get("weekly_age_h"), WEEKLY_WARN_H))
    b = i.get("backup_age_h")
    checks.append({"code": "backup", "status": "unknown" if b is None else "warn" if b > BACKUP_WARN_H else "ok", "value": None if b is None else round(b, 1)})
    checks.append({"code": "rig_count", "status": "ok" if i.get("rigs") == i.get("expected_rigs") else "warn", "value": i.get("rigs")})
    checks.append({"code": "errors_24h", "status": "ok" if not i.get("errors_24h") else "warn", "value": i.get("errors_24h")})
    checks.append({"code": "code_classes", "status": "ok" if i.get("code_classes") else "warn", "value": i.get("code_classes")})
    checks.append({"code": "rate_tiers", "status": "ok" if i.get("tiers_total") and not i.get("tiers_without_rate") else "warn", "value": i.get("tiers_without_rate")})
    order = {"bad": 3, "warn": 2, "unknown": 1, "ok": 0}
    return sorted(checks, key=lambda c: -order[c["status"]])
