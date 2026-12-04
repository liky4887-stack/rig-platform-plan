import sys
from pathlib import Path

# the Frappe app lives under apps/; its logic package does not import frappe
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "apps" / "rig_platform"))
