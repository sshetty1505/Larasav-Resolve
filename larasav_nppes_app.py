"""Standalone read-only NPPES monitor. Run with streamlit run larasav_nppes_app.py."""
import json
from pathlib import Path
import streamlit as st
from larasav_nppes_monitor import fetch_nppes, latest_snapshot, save_snapshot, compare_with_snapshot

st.set_page_config(page_title="Larasav Sync | NPPES Monitor", layout="wide")
st.title("Larasav Sync — NPPES Change Monitor")
st.caption("Read-only public NPPES lookup • Local snapshots • Human review required")
st.info("NPPES registry data is not primary-source license, accreditation, insurance, or credential verification. No CAQH or payer synchronization.")
npi = st.text_input("10-digit NPI", max_chars=10, placeholder="Enter a public NPI")
folder = Path.home() / ".larasav" / "nppes_snapshots"
if st.button("Check NPPES and compare", type="primary"):
    try:
        profile = fetch_nppes(npi)
        previous = latest_snapshot(folder, npi)
        changes = compare_with_snapshot(previous, profile)
        st.subheader("Current public registry profile")
        st.json(profile)
        if changes is None:
            st.info("First observation: no previous snapshot exists. Save a baseline to detect future changes.")
        else:
            st.metric("Changes detected since last saved snapshot", changes["changes_detected"])
            if changes["changes"]:
                st.dataframe(changes["changes"], hide_index=True, use_container_width=True)
                st.warning("Changes are unverified and require human review. No external updates performed.")
            else:
                st.success("No differences in monitored public fields since the last saved snapshot.")
            st.download_button("Download comparison report", json.dumps(changes, indent=2),
                               file_name="larasav_nppes_comparison.json", mime="application/json")
        path = save_snapshot(folder, profile)
        st.success(f"Snapshot saved locally: {path}")
    except Exception as exc:
        st.error(f"Check failed: {exc}")
st.caption("Each click performs one live lookup. Automatic scheduling and notifications are not enabled in this version.")
