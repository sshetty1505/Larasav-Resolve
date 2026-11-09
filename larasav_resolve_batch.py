"""Larasav Resolve batch analyzer and measurable capacity scenarios.

No external integrations. Savings are assumptions, not observed outcomes.
"""
from __future__ import annotations
from collections import Counter
from larasav_resolve import analyze_case

def analyze_batch(cases: list, policy: dict, today: str | None = None) -> dict:
    if not isinstance(cases, list) or len(cases) > 10000:
        raise ValueError("cases must be a list with at most 10000 entries")
    results = [analyze_case(c, policy, today) for c in cases]
    counts = Counter(r["status"] for item in results for r in item["requirements"] if r["required"])
    action_counts = Counter(a["action"] for item in results for a in item["actions"])
    for item in results:
        outstanding = [r for r in item["requirements"] if r["required"] and r["status"] != "complete"]
        expired = sum(r["status"] == "expired" for r in outstanding)
        invalid = sum(r["status"] == "invalid" for r in outstanding)
        actionable = sum(a["action"] != "wait_for_prerequisite" for a in item["actions"])
        score = expired * 4 + invalid * 3 + actionable * 2 + len(outstanding)
        item["triage"] = {"score": score, "priority": "high" if score >= 8 else "medium" if score >= 3 else "low",
                          "basis": "Illustrative rule-based score; not validated against actual risk or deadlines."}
    results.sort(key=lambda item: (-item["triage"]["score"], str(item["case_id"])))
    return {
        "cases": len(results),
        "ready_for_human_review": sum(bool(r["ready_for_human_final_review"]) for r in results),
        "cases_with_blockers": sum(any(r["blocked_by"] for r in item["requirements"]) for item in results),
        "requirement_status_counts": dict(counts),
        "action_counts": dict(action_counts),
        "results": results,
    }

def capacity_scenario(cases_per_month: int, manual_minutes: float,
                      reduction_fraction: float, loaded_hourly_cost: float,
                      monthly_software_cost: float = 0) -> dict:
    if not isinstance(cases_per_month, int) or cases_per_month < 0:
        raise ValueError("cases_per_month must be a nonnegative integer")
    if manual_minutes < 0 or loaded_hourly_cost < 0 or monthly_software_cost < 0:
        raise ValueError("costs and minutes cannot be negative")
    if not 0 <= reduction_fraction <= 1:
        raise ValueError("reduction_fraction must be between 0 and 1")
    hours = cases_per_month * manual_minutes * reduction_fraction / 60
    gross = hours * loaded_hourly_cost
    return {
        "hypothetical_hours_freed_monthly": round(hours, 2),
        "hypothetical_labor_capacity_value_monthly_usd": round(gross, 2),
        "hypothetical_net_value_after_software_only_usd": round(gross - monthly_software_cost, 2),
        "warning": "Scenario only, not observed savings. Freed capacity does not imply payroll reductions. Excludes implementation, oversight and other costs.",
    }
