"""Read-only NPPES snapshot monitoring for Larasav Sync.

NPPES is a public registry, not license or credential verification.
Only fetch public registry fields. Never submit external changes.
"""
from datetime import datetime, timezone
from pathlib import Path
import json
import re
import urllib.parse
import urllib.request

API = "https://npiregistry.cms.hhs.gov/api/"
FIELDS = ("npi", "legal_name", "practice_address", "practice_phone")
MAX_BYTES = 2_000_000


def normalize_nppes(record):
    basic = record.get("basic") or {}
    addresses = record.get("addresses") or []
    practice = next((a for a in addresses if a.get("address_purpose") == "LOCATION"), {})
    if record.get("enumeration_type") == "NPI-2":
        kind = "facility"
        name = basic.get("organization_name", "")
    else:
        kind = "practitioner"
        name = " ".join(str(basic.get(k, "")).strip() for k in ("first_name", "last_name")).strip()
    address = ", ".join(str(practice.get(k, "")).strip() for k in
                        ("address_1", "address_2", "city", "state", "postal_code") if practice.get(k))
    return {
        "profile_id": "NPPES-" + str(record["number"]),
        "provider_type": kind,
        "npi": str(record["number"]),
        "legal_name": name,
        ("facility_address" if kind == "facility" else "practice_address"): address,
        ("facility_phone" if kind == "facility" else "practice_phone"): practice.get("telephone_number", ""),
    }


def fetch_nppes(npi, opener=None):
    npi = str(npi).strip()
    if not re.fullmatch(r"\d{10}", npi):
        raise ValueError("NPI must contain exactly 10 digits")
    url = API + "?" + urllib.parse.urlencode({"number": npi, "version": "2.1"})
    request = urllib.request.Request(url, headers={"User-Agent": "LarasavSyncPrototype/0.1"})
    fetch = opener or urllib.request.urlopen
    with fetch(request, timeout=15) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("NPPES response exceeded size limit")
    data = json.loads(raw)
    matches = [r for r in data.get("results", []) if str(r.get("number")) == npi]
    if len(matches) != 1:
        raise ValueError("No unique NPPES record found for this NPI")
    return normalize_nppes(matches[0])


def save_snapshot(directory, profile, timestamp=None):
    """Persist immutable timestamped JSON snapshots in an explicitly selected local directory."""
    npi = str(profile.get("npi", ""))
    if not re.fullmatch(r"\d{10}", npi):
        raise ValueError("Invalid NPI in snapshot")
    stamp = timestamp or datetime.now(timezone.utc)
    stamp = stamp.astimezone(timezone.utc)
    payload = {"source": "NPPES", "retrieved_at_utc": stamp.isoformat(),
               "profile": profile, "source_is_primary_credential_verification": False}
    folder = Path(directory) / npi
    folder.mkdir(parents=True, exist_ok=True)
    filename = folder / (stamp.strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    with filename.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
    return filename


def latest_snapshot(directory, npi):
    npi = str(npi)
    if not re.fullmatch(r"\d{10}", npi):
        raise ValueError("Invalid NPI")
    folder = Path(directory) / npi
    snapshots = sorted(folder.glob("*.json")) if folder.exists() else []
    if not snapshots:
        return None
    with snapshots[-1].open(encoding="utf-8") as handle:
        return json.load(handle)


def compare_with_snapshot(previous_snapshot, current_profile):
    from larasav_sync import compare_profiles
    if previous_snapshot is None:
        return None
    previous = previous_snapshot["profile"]
    if previous.get("npi") != current_profile.get("npi"):
        raise ValueError("NPI mismatch between snapshots")
    return compare_profiles(previous, current_profile)
