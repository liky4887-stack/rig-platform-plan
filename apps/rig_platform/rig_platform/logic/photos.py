"""Report photos, server rules (owner-added, roadmap offline photos; owner decision: 1280 px, IndexedDB queue, attach to the draft after sync, max 5 per report).
The browser compresses to 1280 px JPEG. The server does not trust that: it checks size, the JPEG signature, the slot number and the count.
Slots make a resend harmless: file name is <client_id>-<slot>.jpg, and an existing name is answered "duplicate" without a second file."""
import re

MAX_PHOTOS = 5
MAX_BYTES = 1_500_000
CLIENT_ID = re.compile(r"^tab-[a-z0-9-]{1,40}$")


def file_name(client_id: str, slot: int) -> str:
    return f"{client_id}-{slot}.jpg"


def check(client_id: str, slot, content: bytes, existing_names) -> str:
    """Return ok, duplicate, or an error code (bad_client, bad_slot, too_big, not_jpeg, too_many)."""
    if not CLIENT_ID.match(client_id or ""):
        return "bad_client"
    try:
        slot = int(slot)
    except (TypeError, ValueError):
        return "bad_slot"
    if not 0 <= slot < MAX_PHOTOS:
        return "bad_slot"
    if file_name(client_id, slot) in set(existing_names):
        return "duplicate"
    if len(content or b"") > MAX_BYTES:
        return "too_big"
    if not (content or b"").startswith(b"\xff\xd8\xff"):
        return "not_jpeg"
    if len(set(existing_names)) >= MAX_PHOTOS:
        return "too_many"
    return "ok"
