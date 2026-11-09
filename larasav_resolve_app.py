"""Larasav Resolve prototype UI. Run: streamlit run larasav_resolve_app.py

Standalone screen; does not modify the legacy CertifySS app.
"""
import json
from pathlib import Path
import streamlit as st
from larasav_resolve import analyze_case
from larasav_resolve_batch import analyze_batch, capacity_scenario

st.set_page_config(page_title="Larasav Resolve | Prototype", page_icon="🔎", layout="wide")
st.title("Larasav Resolve")
st.caption("Provisional brand · Synthetic-data prototype · Human review required")
st.info("This prototype does not send emails, verify primary sources, or approve cases.")
root = Path(__file__).resolve().parent
sample_case = json.loads((root / "examples/larasav_supplier_case.json").read_text())
sample_policy = json.loads((root / "examples/larasav_supplier_policy.json").read_text())
a, b = st.columns(2)
with a:
    case_file = st.file_uploader("Case JSON", type=["json"])
with b:
    policy_file = st.file_uploader("Policy JSON", type=["json"])
try:
    case = json.load(case_file) if case_file else sample_case
    policy = json.load(policy_file) if policy_file else sample_policy
    result = analyze_case(case, policy)
except (ValueError, TypeError, json.JSONDecodeError) as exc:
    st.error(f"Unable to analyze case: {exc}")
    st.stop()
st.subheader(f"Case: {result['case_id']}")
c1, c2, c3 = st.columns(3)
c1.metric("Requirements", len(result["requirements"]))
c2.metric("Outstanding", sum(x["status"] != "complete" and x["required"] for x in result["requirements"]))
c3.metric("Proposed actions", len(result["actions"]))
if result["ready_for_human_final_review"]:
    st.success("Requirements present; ready for human final review. Not an approval.")
else:
    st.warning("Outstanding requirements or dependencies detected.")
st.subheader("Evidence and blockers")
st.dataframe([{"Requirement":r["label"],"Status":r["status"],"Reason":r["reason"],
               "Source":r["source"] or "Not supplied","Blocked by":", ".join(r["blocked_by"])}
              for r in result["requirements"]], use_container_width=True, hide_index=True)
st.subheader("Recommended next steps")
for action in result["actions"]:
    st.write("• " + action["description"] + " — **human approval required**")
if result["draft_follow_up"]:
    st.subheader("Editable follow-up draft (not sent)")
    st.text_area("Draft", value=result["draft_follow_up"], height=120)
st.download_button("Download analysis JSON", json.dumps(result, indent=2),
                   file_name="larasav_resolve_analysis.json", mime="application/json")

st.divider()
st.header("Portfolio analyzer")
st.caption("Upload a JSON list of cases. Use synthetic or explicitly authorized data only.")
batch_file = st.file_uploader("Batch case list (JSON)", type=["json"], key="batch")
if batch_file:
    try:
        cases = json.load(batch_file)
        batch = analyze_batch(cases, policy)
        m1, m2, m3 = st.columns(3)
        m1.metric("Cases", batch["cases"])
        m2.metric("Ready for human review", batch["ready_for_human_review"])
        m3.metric("Cases with blocked dependencies", batch["cases_with_blockers"])
        st.dataframe([{"Case":x["case_id"],
                       "Outstanding":sum(r["required"] and r["status"]!="complete" for r in x["requirements"]),
                       "Actions":len(x["actions"]),
                       "Priority":x["triage"]["priority"],
                       "Triage score":x["triage"]["score"]} for x in batch["results"]],
                     use_container_width=True,hide_index=True)
        st.caption("Priority is an illustrative rules-based ordering, not a validated risk prediction.")
        st.download_button("Download batch findings",json.dumps(batch,indent=2),
                           "larasav_batch_analysis.json","application/json")
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        st.error(f"Batch analysis failed: {exc}")
st.divider()
st.header("Financial scenario explorer")
st.caption("Hypothetical capacity value only; these inputs are not measured customer results.")
v1,v2 = st.columns(2)
with v1:
    monthly_cases=st.number_input("Cases per month",min_value=0,value=500,step=50)
    handling=st.number_input("Manual minutes per case",min_value=0.0,value=30.0,step=5.0)
    reduction=st.slider("Hypothetical time reduction (%)",0,100,30)
with v2:
    hourly=st.number_input("Loaded hourly cost (USD)",min_value=0.0,value=35.0,step=5.0)
    software=st.number_input("Software cost per month (USD)",min_value=0.0,value=1000.0,step=100.0)
scenario=capacity_scenario(int(monthly_cases),handling,reduction/100,hourly,software)
q1,q2,q3=st.columns(3)
q1.metric("Hours freed / month",scenario["hypothetical_hours_freed_monthly"])
q2.metric("Gross capacity value / month",f"${scenario['hypothetical_labor_capacity_value_monthly_usd']:,.2f}")
q3.metric("Net after software only",f"${scenario['hypothetical_net_value_after_software_only_usd']:,.2f}")
st.warning(scenario["warning"])

st.divider()
st.header("Larasav Sync — Provider Change Detection (Prototype)")
st.caption("Synthetic practitioner and facility profile comparison. No CAQH connection or automatic updates.")
from larasav_sync import compare_profiles
sync_samples = json.loads((root / "examples/larasav_sync_profiles.json").read_text())
provider_kind = st.radio("Provider type", ["practitioner", "facility"], horizontal=True)
sample = sync_samples[provider_kind]
left, right = st.columns(2)
with left:
    old_profile = st.text_area("Previous profile (JSON)", json.dumps(sample["previous"], indent=2), height=260, key="sync_old_" + provider_kind)
with right:
    new_profile = st.text_area("Proposed profile (JSON)", json.dumps(sample["proposed"], indent=2), height=260, key="sync_new_" + provider_kind)
try:
    sync_result = compare_profiles(json.loads(old_profile), json.loads(new_profile))
    st.metric("Changes detected", sync_result["changes_detected"])
    if sync_result["changes"]:
        st.dataframe(sync_result["changes"], use_container_width=True, hide_index=True)
        st.warning("Review and authorization required before any real-world update.")
    else:
        st.success("No differences in the supported fields.")
    st.download_button("Download change report", json.dumps(sync_result, indent=2), "larasav_sync_changes.json", "application/json")
except (ValueError, TypeError, json.JSONDecodeError) as exc:
    st.error(f"Unable to compare profiles: {exc}")
