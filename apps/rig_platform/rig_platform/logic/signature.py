"""Report fingerprint and signed-report record (rules: fingerprint_12, build_logged, company_man_signs).

The review's design (DD-02) signs with a per-signer key pair in tablet secure hardware. That part
needs the device and is OPEN here. This module covers only what the review states in full: the short
fingerprint shown at signing (at least 12 characters) and the log of which app build signed.
"""
from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass

BITS_PER_CHAR = 5  # base32: 10 characters = 50 bits, 12 = 60 bits, as the review counts them
MIN_FINGERPRINT_CHARS = 12
_ALPHABET = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567")


class SignatureError(ValueError):
    pass


def canonical(payload: dict) -> bytes:
    """One byte form per report: sorted keys, no spaces, UTF-8."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fingerprint(payload: dict, chars: int = MIN_FINGERPRINT_CHARS) -> str:
    if chars < MIN_FINGERPRINT_CHARS:
        raise SignatureError(f"fingerprint must be at least {MIN_FINGERPRINT_CHARS} characters, got {chars}")
    digest = hashlib.sha256(canonical(payload)).digest()
    return base64.b32encode(digest).decode("ascii").rstrip("=")[:chars]


def valid_fingerprint_text(text: str) -> bool:
    return len(text) >= MIN_FINGERPRINT_CHARS and set(text) <= _ALPHABET


def search_seconds(chars: int, hashes_per_second: float) -> float:
    """Time to try every fingerprint of this length once at the given rate (the review's brute-force argument)."""
    return 2.0 ** (BITS_PER_CHAR * chars) / hashes_per_second


@dataclass(frozen=True)
class SignedReport:
    rig: str
    report_date: str
    signer: str
    signer_role: str
    app_build: str
    fingerprint: str


def sign_record(rig: str, report_date: str, signer: str, app_build: str, payload: dict, signer_role: str = "company man") -> SignedReport:
    if not app_build:
        raise SignatureError("the signing app build must be logged")
    return SignedReport(rig, report_date, signer, signer_role, app_build, fingerprint(payload))


def verify(record: SignedReport, payload: dict) -> bool:
    """The full copy that reaches the operator on sync is checked against the fingerprint shown at signing."""
    if not valid_fingerprint_text(record.fingerprint):
        return False
    return fingerprint(payload, len(record.fingerprint)) == record.fingerprint
