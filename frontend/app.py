import os
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import date

# Reads from Streamlit Cloud Secrets first, then env var, then localhost
API_URL = st.secrets.get("API_URL", os.getenv("API_URL", "http://127.0.0.1:8000")).rstrip("/")
STATUSES = ["Applied", "OA", "Interview", "Offer", "Rejected"]

st.set_page_config(page_title="Job Application Tracker", layout="wide")
st.title("💼 Job Application Tracker")

# --- Sidebar: Add New Application ---
with st.sidebar:
    st.header("Log New Application")
    with st.form("add_job_form", clear_on_submit=True):
        company = st.text_input("Company")
        role = st.text_input("Role")
        status = st.selectbox("Status", STATUSES)
        applied_date = st.date_input("Applied Date", value=date.today())
        notes = st.text_area("Notes (Optional)")
        submitted = st.form_submit_button("Add Application")

        if submitted:
            if not company or not role:
                st.error("Company and Role are required.")
            else:
                payload = {
                    "company": company,
                    "role": role,
                    "status": status,
                    "applied_date": str(applied_date),
                    "notes": notes,
                }
                try:
                    res = requests.post(f"{API_URL}/applications", json=payload, timeout=60)
                    if res.status_code == 201:
                        st.success(f"Added {company}!")
                        st.rerun()
                    else:
                        st.error(f"Failed to add application (Status {res.status_code}).")
                except requests.exceptions.RequestException as e:
                    st.error(f"Request failed: {e}")

# --- Fetch Data ---
try:
    response = requests.get(f"{API_URL}/applications", timeout=60)
    response.raise_for_status()
    data = response.json()
except requests.exceptions.ConnectionError:
    st.error(f"Cannot connect to FastAPI backend at `{API_URL}`. Make sure it is running.")
    st.stop()
except requests.exceptions.RequestException as e:
    st.error(f"Error fetching data from backend: {e}")
    st.stop()

if not data:
    st.info("No applications logged yet. Add your first one using the sidebar!")
    st.stop()

df = pd.DataFrame(data)

# --- Top Metrics ---
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Applications", len(df))
c2.metric("Interviews", len(df[df["status"] == "Interview"]))
c3.metric("Offers", len(df[df["status"] == "Offer"]))
c4.metric("Active (In Progress)", len(df[df["status"].isin(["Applied", "OA", "Interview"])]))

# --- Chart & Table ---
col_left, col_right = st.columns([1, 2])

with col_left:
    st.subheader("Status Breakdown")
    status_counts = df["status"].value_counts().reset_index()
    status_counts.columns = ["Status", "Count"]
    fig = px.bar(status_counts, x="Status", y="Count", color="Status", text_auto=True)
    fig.update_layout(showlegend=False, margin=dict(t=10, b=10, l=10, r=10))
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("Applications")
    st.dataframe(
        df[["id", "company", "role", "status", "applied_date", "notes"]],
        use_container_width=True,
        hide_index=True,
    )

# --- Quick Update / Delete ---
st.divider()
st.subheader("Update or Delete Application")
job_options = {f"#{row['id']} - {row['company']} ({row['role']})": row for row in data}
selected_label = st.selectbox("Select Application", list(job_options.keys()))
selected_job = job_options[selected_label]

u1, u2, u3 = st.columns([1, 2, 1])
new_status = u1.selectbox("New Status", STATUSES, index=STATUSES.index(selected_job["status"]))
new_notes = u2.text_input("Update Notes", value=selected_job["notes"] or "")

with u3:
    st.write("")
    st.write("")
    btn_col1, btn_col2 = st.columns(2)
    if btn_col1.button("Save"):
        res = requests.patch(
            f"{API_URL}/applications/{selected_job['id']}",
            json={"status": new_status, "notes": new_notes},
            timeout=60,
        )
        if res.status_code == 200:
            st.success("Updated!")
            st.rerun()
        else:
            st.error("Failed to update.")
    if btn_col2.button("Delete", type="primary"):
        res = requests.delete(f"{API_URL}/applications/{selected_job['id']}", timeout=60)
        if res.status_code == 204:
            st.warning("Deleted!")
            st.rerun()
        else:
            st.error("Failed to delete.")