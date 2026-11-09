"""Larasav Sync proof of concept: deterministic change detection, not CAQH integration.

Use synthetic or explicitly authorized records only. No portal access or external writes.
"""
from datetime import date

FIELDS = {
    "practitioner": ("npi", "legal_name", "practice_address", "practice_phone", "license_number", "license_expiration", "malpractice_expiration"),
    "facility": ("npi", "legal_name", "facility_address", "facility_phone", "facility_license", "license_expiration", "accreditation_expiration", "insurance_expiration"),
}
SENSITIVE = {"npi", "legal_name", "license_number", "facility_license"}
def compare_profiles(previous: dict, proposed: dict, as_of: str | None = None) -> dict:
    """Return changes requiring confirmation; never automatically approve or submit them."""
    if not isinstance(previous, dict) or not isinstance(proposed, dict):
        raise ValueError("Both profiles must be JSON objects")
    kind = previous.get("provider_type")
    if kind not in FIELDS or proposed.get("provider_type") != kind:
        raise ValueError("Both profiles must have the same supported provider_type")
    today = date.fromisoformat(as_of) if as_of else date.today()
    changes = []
    for field in FIELDS[kind]:
        old, new = previous.get(field), proposed.get(field)
        if old == new:
            continue
        status = "review_required"
        if new is None or new == "":
            status = "missing_proposed_value"
        elif field.endswith("_expiration"):
            try:
                if date.fromisoformat(str(new)) < today:
                    status = "proposed_date_expired"
            except ValueError:
                status = "invalid_proposed_date"
        changes.append({
            "field": field, "previous": old, "proposed": new, "status": status,
            "review_priority": "high" if field in SENSITIVE or status != "review_required" else "normal",
            "next_action": "Confirm against an authorized source and obtain appropriate approval before updating any destination",
        })
    return {
        "provider_type": kind, "profile_id": previous.get("profile_id", "demo"),
        "changes_detected": len(changes), "changes": changes,
        "requires_human_review": bool(changes),
        "external_updates_performed": 0,
        "notice": "Synthetic demonstration only. No CAQH access, synchronization, or attestation."
    }
