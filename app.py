import json
from datetime import datetime
from typing import Any, Dict, List

import requests
import streamlit as st

# ---------- Page config ----------
st.set_page_config(
    page_title="Company Qualification – API Tester",
    page_icon="🧪",
    layout="centered",
)

# ---------- Helpers ----------
KNOWN_FIELDS = {
    "qualification",
    "reason",
    "tags",
    "needs_manual_review",
    "b2b",
    "revenue_band",
    "digital_footprint",
    "resource_constraints",
    "marketing_modernity",
    "implementation_complexity",
    "outcome_gap",
    "us_presence",
    "funding_stage",
    "well_funded_startup",
}


def normalize_url(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return url
    if not (url.startswith("http://") or url.startswith("https://")):
        url = "https://" + url
    return url


def bool_badge(label: str, value: Any):
    icon = "✅" if bool(value) else "❌"
    st.markdown(f"**{label}:** {icon}")


def tag_chips(tags: List[str]):
    if not tags:
        return
    st.markdown(
        """
        <style>
        .tags {display:flex; flex-wrap:wrap; gap:6px; margin:4px 0 0 0;}
        .tag {padding:4px 8px; border-radius:999px; background:#111827; color:#FFFFFF; font-size:12px;}
        </style>
        """,
        unsafe_allow_html=True,
    )
    chips = "".join([f"<span class='tag'>{t}</span>" for t in tags])
    st.markdown(f"<div class='tags'>{chips}</div>", unsafe_allow_html=True)


def kv_table(data: Dict[str, Any], title: str = "Other Fields"):
    if not data:
        return
    with st.expander(title, expanded=False):
        # Pretty-print any extra/unknown fields
        st.json(data)


# ---------- Secrets & API URL ----------
API_URL = st.secrets.get("API_URL")

st.title("🧪 Company Qualification – API Tester")
st.caption("Enter a company and send a test request to your qualification API.")

if not API_URL:
    st.warning(
        "No API URL found in secrets. Add `API_URL` to your Streamlit secrets to enable requests."
    )

# ---------- Sidebar ----------
with st.sidebar:
    st.subheader("Quick Tips")
    st.markdown("- Website can be `example.com` or `https://example.com` (we'll normalize).\n- Use the **Download JSON** button to save results.\n- Check **History** below to revisit prior requests.")

# ---------- Session State ----------
if "history" not in st.session_state:
    st.session_state.history = []  # list of {timestamp, payload, status_code, data|error}

# Prefill example values once
if "company_website" not in st.session_state:
    st.session_state.company_website = "example.com"
if "company_name" not in st.session_state:
    st.session_state.company_name = "Example Inc."

# ---------- Input Form ----------
with st.form("qualify_form", clear_on_submit=False):
    company_website = st.text_input(
        "Company Website",
        key="company_website",
        placeholder="https://example.com",
        help="We'll add https:// if you omit it.",
    )
    company_name = st.text_input(
        "Company Name",
        key="company_name",
        placeholder="Example Inc.",
    )
    col_a, col_b = st.columns([1, 1])
    with col_a:
        submitted = st.form_submit_button("Submit", type="primary")
    with col_b:
        clear = st.form_submit_button("Clear Inputs")

if clear:
    st.session_state.company_website = ""
    st.session_state.company_name = ""
    st.rerun()

# ---------- Submit Logic ----------
if submitted:
    website = normalize_url(company_website)
    name = (company_name or "").strip()

    if not website or not name:
        st.error("Both **Company Website** and **Company Name** are required.")
    elif not API_URL:
        st.error("Missing `API_URL` in secrets; set it to enable requests.")
    else:
        payload = {"company_website": website, "company_name": name}
        with st.spinner("Calling API..."):
            try:
                resp = requests.post(API_URL, json=payload, timeout=45)
                status = resp.status_code
                resp.raise_for_status()
                data = resp.json()

                # Keep unknown fields for display
                extras = {k: v for k, v in data.items() if k not in KNOWN_FIELDS}

                st.success("Success!")
                st.caption(f"Status: {status}")

                # ------- Layout -------
                top = st.container()
                left, right = st.columns([2, 1], gap="large")

                with top:
                    st.subheader("Summary")
                    st.markdown(
                        f"**Qualification:** {data.get('qualification', '—')}"
                    )
                    if data.get("reason"):
                        st.write(data["reason"])
                    tag_chips(data.get("tags", []))

                with left:
                    st.divider()
                    st.subheader("Business Profile")
                    st.markdown(
                        f"**Revenue Band:** {data.get('revenue_band', '—')}  ")
                    st.markdown(
                        f"**Marketing Modernity:** {data.get('marketing_modernity', '—')}  ")
                    st.markdown(
                        f"**Funding Stage:** {data.get('funding_stage', '—')}  ")

                    st.subheader("Indicators")
                    st.markdown(
                        f"**Digital Footprint:** {data.get('digital_footprint', '—')}  ")
                    st.markdown(
                        f"**Implementation Complexity:** {data.get('implementation_complexity', '—')}  ")
                    st.markdown(
                        f"**Outcome Gap:** {data.get('outcome_gap', '—')}  ")

                with right:
                    st.divider()
                    st.subheader("Flags")
                    bool_badge("B2B", data.get("b2b"))
                    bool_badge("US Presence", data.get("us_presence"))
                    bool_badge("Needs Manual Review", data.get("needs_manual_review"))
                    bool_badge("Resource Constraints", data.get("resource_constraints"))
                    bool_badge("Well-Funded Startup", data.get("well_funded_startup"))

                kv_table(extras, title="Other / Additional Fields")

                # Raw + Download
                with st.expander("Raw JSON", expanded=False):
                    st.json(data)
                    st.download_button(
                        label="Download JSON",
                        data=json.dumps(data, indent=2).encode("utf-8"),
                        file_name=f"qualification_{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}.json",
                        mime="application/json",
                    )

                # History
                st.session_state.history.insert(
                    0,
                    {
                        "timestamp": datetime.utcnow().isoformat() + "Z",
                        "payload": payload,
                        "status": status,
                        "data": data,
                    },
                )

            except requests.exceptions.HTTPError:
                # Try to surface error body if JSON/text
                err_text = None
                try:
                    err_text = resp.text
                except Exception:
                    pass
                st.error(f"Request failed with status {resp.status_code}.")
                if err_text:
                    with st.expander("Error response body"):
                        st.code(err_text)
                st.session_state.history.insert(
                    0,
                    {
                        "timestamp": datetime.utcnow().isoformat() + "Z",
                        "payload": payload,
                        "status": resp.status_code,
                        "error": err_text or "HTTP error",
                    },
                )
            except requests.exceptions.RequestException as e:
                st.error(f"Request error: {e}")
                st.session_state.history.insert(
                    0,
                    {
                        "timestamp": datetime.utcnow().isoformat() + "Z",
                        "payload": payload,
                        "status": None,
                        "error": str(e),
                    },
                )

# ---------- History Viewer ----------
if st.session_state.history:
    with st.expander("History", expanded=False):
        for i, item in enumerate(st.session_state.history[:10]):
            st.markdown(f"**{i+1}. {item['timestamp']}** – Status: {item.get('status', '—')}")
            st.code(json.dumps(item.get("payload"), indent=2), language="json")
            if item.get("data"):
                st.json(item["data"])
            elif item.get("error"):
                st.code(str(item["error"]))
            st.divider()