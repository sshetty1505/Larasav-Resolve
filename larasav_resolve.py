"""Larasav Resolve: dependency-aware case recovery. Standard library only.

Deterministic and auditable. No external messages, LLM calls, or policy waivers.
Use only synthetic or explicitly authorized data.
"""
from __future__ import annotations
import json
from datetime import date
from pathlib import Path

SUPPORTED_KINDS = {"text", "date", "document", "approval"}

def analyze_case(case: dict, policy: dict, today: str | None = None) -> dict:
    """Compare a case to a policy and return evidence-grounded recovery actions."""
    if not isinstance(case, dict) or not isinstance(policy, dict):
        raise ValueError("case and policy must be objects")
    rules = policy.get("requirements")
    if not isinstance(rules, list) or not rules:
        raise ValueError("policy.requirements must be a nonempty list")
    as_of = date.fromisoformat(today) if today else date.today()
    facts = case.get("facts", {})
    if not isinstance(facts, dict):
        raise ValueError("case.facts must be an object")
    seen = set()
    results = []
    for rule in rules:
        key = rule.get("key")
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError("requirement keys must be unique nonempty strings")
        seen.add(key)
        kind = rule.get("kind", "text")
        if kind not in SUPPORTED_KINDS:
            raise ValueError(f"unsupported requirement kind: {kind}")
        value = facts.get(key)
        source = None
        expiry = None
        if isinstance(value, dict):
            source = value.get("source")
            expiry = value.get("expires_on")
            value = value.get("value")
        status = "complete"
        reason = "Present; human verification may still be required."
        if value is None or value == "" or value == []:
            status, reason = "missing", "Required information not supplied."
        elif kind == "approval" and value is not True:
            status, reason = "missing", "Approval has not been granted."
        elif kind == "date":
            try:
                date.fromisoformat(str(value))
            except (ValueError, TypeError):
                status, reason = "invalid", "Date is not in ISO YYYY-MM-DD format."
        if status == "complete" and expiry is not None:
            try:
                if date.fromisoformat(str(expiry)) < as_of:
                    status, reason = "expired", f"Evidence expired on {expiry}."
            except (ValueError, TypeError):
                status, reason = "invalid", "Evidence expiration date is invalid."
        results.append({
            "key": key, "label": rule.get("label", key), "kind": kind,
            "status": status, "reason": reason, "source": source,
            "depends_on": rule.get("depends_on", []),
            "owner": rule.get("owner", "external"),
            "required": rule.get("required", True),
        })
    by_key = {r["key"]: r for r in results}
    for r in results:
        deps = r["depends_on"]
        if not isinstance(deps, list) or any(d not in by_key or d == r["key"] for d in deps):
            raise ValueError(f"invalid dependency for {r['key']}")
    def visit(k, active, done):
        if k in active:
            raise ValueError("cyclic requirement dependencies")
        if k in done:
            return
        active.add(k)
        for d in by_key[k]["depends_on"]:
            visit(d, active, done)
        active.remove(k)
        done.add(k)
    completed = set()
    order = []
    def topo(k, done):
        if k in done:
            return
        for d in by_key[k]["depends_on"]:
            topo(d, done)
        done.add(k)
        order.append(k)
    for k in by_key:
        visit(k, set(), completed)
    done_order = set()
    for k in by_key:
        topo(k, done_order)
    for key in order:
        r = by_key[key]
        blocked = [d for d in r["depends_on"] if by_key[d]["status"] != "complete"]
        r["blocked_by"] = blocked
        if blocked and r["status"] == "complete":
            r["status"] = "blocked"
            r["reason"] = "Prerequisite not complete: " + ", ".join(blocked)
    actions = []
    for r in results:
        if r["status"] == "complete" or not r["required"]:
            continue
        if r["blocked_by"]:
            actions.append({"requirement": r["key"], "action": "wait_for_prerequisite",
                            "description": "Resolve prerequisites first: " + ", ".join(r["blocked_by"]),
                            "requires_human_approval": True})
        elif r["owner"] == "internal":
            actions.append({"requirement": r["key"], "action": "internal_review",
                            "description": "Assign an internal reviewer to resolve " + r["label"],
                            "requires_human_approval": True})
        else:
            actions.append({"requirement": r["key"], "action": "request_evidence",
                            "description": "Request or correct " + r["label"] + " from an authorized contact",
                            "requires_human_approval": True})
    external = [r["label"] for r in results if r["required"] and r["status"] != "complete"
                and not r["blocked_by"] and r["owner"] != "internal"]
    ready = all(r["status"] == "complete" for r in results if r["required"])
    return {
        "case_id": case.get("case_id", "unknown"), "policy_id": policy.get("policy_id", "unknown"),
        "as_of": as_of.isoformat(), "ready_for_human_final_review": ready,
        "requirements": results, "actions": actions,
        "draft_follow_up": ("Please review and provide the following outstanding items: "
                            + "; ".join(external) + ". Thank you.") if external else None,
        "notice": "Decision support only. No communications sent; human verification and approval required."
    }

def load_and_analyze(case_path: str, policy_path: str, today: str | None = None) -> dict:
    return analyze_case(json.loads(Path(case_path).read_text()),
                        json.loads(Path(policy_path).read_text()), today)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Larasav Resolve synthetic case analyzer")
    parser.add_argument("case")
    parser.add_argument("policy")
    parser.add_argument("--today", help="ISO date for reproducible testing")
    args = parser.parse_args()
    print(json.dumps(load_and_analyze(args.case, args.policy, args.today), indent=2))
