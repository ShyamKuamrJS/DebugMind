import html

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="DebugMind · AI Failure Investigator", page_icon="🔍", layout="wide")

# ---------- colours ----------
SEVERITY_COLORS = {"CRITICAL": "#EF4444", "FATAL": "#EF4444", "ERROR": "#F59E0B"}
SEVERITY_RANK = {"CRITICAL": 0, "FATAL": 0, "ERROR": 1}
CATEGORY_COLORS = {
    "database": "#6366F1", "network": "#06B6D4", "null-reference": "#F59E0B",
    "memory": "#EF4444", "config": "#10B981", "other": "#9CA3AF",
}

# ---------- custom styling ----------
st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1250px;}
.hero {padding: 1.6rem 2rem; border-radius: 16px; margin-bottom: 1.2rem;
       background: linear-gradient(135deg, #1E1B4B 0%, #0F172A 70%); border: 1px solid #312E81;}
.hero h1 {margin: 0; font-size: 2.1rem; color: #F9FAFB;}
.hero p {margin: .4rem 0 0; color: #A5B4FC; font-size: 1rem;}
.kpi {background: #111827; border: 1px solid #1F2937; border-radius: 14px; padding: 1rem 1.2rem;}
.kpi .label {color: #9CA3AF; font-size: .75rem; text-transform: uppercase; letter-spacing: .06em;}
.kpi .value {color: #F9FAFB; font-size: 2rem; font-weight: 700; margin-top: .2rem;}
.badge {display: inline-block; padding: .18rem .65rem; border-radius: 999px; font-size: .72rem;
        font-weight: 700; margin-right: .4rem; color: white; letter-spacing: .03em;}
.pattern {font-family: Consolas, monospace; color: #F3F4F6; font-size: 1rem; margin: .5rem 0 .2rem;}
.muted {color: #9CA3AF; font-size: .82rem;}
.section-title {font-size: 1.15rem; font-weight: 700; color: #E5E7EB; margin: 1.2rem 0 .6rem;}
</style>
""", unsafe_allow_html=True)


# ---------- helpers ----------
def badge(text, color):
    return f'<span class="badge" style="background:{color}">{html.escape(str(text))}</span>'


def kpi(col, label, value, accent):
    col.markdown(
        f'<div class="kpi" style="border-top: 3px solid {accent}">'
        f'<div class="label">{label}</div><div class="value">{value}</div></div>',
        unsafe_allow_html=True,
    )


def section(title):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)


def api_is_alive():
    try:
        return requests.get(f"{API_URL}/", timeout=3).status_code == 200
    except requests.exceptions.RequestException:
        return False


def get_report(failure_id):
    try:
        r = requests.get(f"{API_URL}/reports/{failure_id}", timeout=10)
        return r.text if r.status_code == 200 else None
    except requests.exceptions.RequestException:
        return None


def style_chart(fig, height=320):
    fig.update_layout(
        template="plotly_dark", height=height, margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#D1D5DB"), showlegend=False,
    )
    return fig


# ---------- sidebar ----------
with st.sidebar:
    st.markdown("## 🔍 DebugMind")
    st.caption("AI Software Failure Investigator")
    if api_is_alive():
        st.success("API connected", icon="✅")
    else:
        st.error("API offline", icon="❌")
    st.divider()
    st.markdown("**How it works**")
    st.markdown(
        "1. 📥 Upload a log file\n"
        "2. 🔎 Errors are detected\n"
        "3. 🔁 Recurring failures grouped\n"
        "4. 🧠 AI finds the root cause\n"
        "5. 📄 Incident reports generated"
    )
    st.divider()
    st.caption("v0.2.0 · FastAPI · Streamlit · Groq")

if not api_is_alive():
    st.error("Can't reach the DebugMind API. Start it in another terminal:")
    st.code("python -m uvicorn app.main:app --reload", language="powershell")
    st.stop()

# ---------- hero header ----------
st.markdown("""
<div class="hero">
  <h1>🔍 DebugMind</h1>
  <p>Upload application logs. Find root causes in seconds, not hours.</p>
</div>
""", unsafe_allow_html=True)

tab_analyze, tab_history = st.tabs(["📤  Analyze logs", "📚  Failure history"])


# ======================= TAB 1: ANALYZE =======================
with tab_analyze:
    col_up, col_btn = st.columns([4, 1], vertical_alignment="bottom")
    uploaded = col_up.file_uploader("Upload a log file", type=["log", "txt"])
    analyze_clicked = col_btn.button("🚀 Analyze", type="primary", width="stretch",
                                     disabled=uploaded is None)

    if analyze_clicked and uploaded:
        with st.spinner("Investigating failures..."):
            try:
                r = requests.post(f"{API_URL}/upload",
                                  files={"file": (uploaded.name, uploaded.getvalue())},
                                  timeout=300)
                r.raise_for_status()
                st.session_state["last_result"] = r.json()
            except requests.exceptions.RequestException as err:
                st.error(f"Analysis failed: {err}")

    data = st.session_state.get("last_result")

    # ----- welcome screen -----
    if not data:
        st.info("Upload a `.log` or `.txt` file and click **Analyze** to start an investigation.",
                icon="👋")
        st.markdown("**Supported log format**")
        st.code("2026-11-25 10:15:33 ERROR [payment-service] Connection timeout to db-primary",
                language="text")
        st.stop()

    failures = sorted(
        data["failures"],
        key=lambda f: (SEVERITY_RANK.get(f["level"], 9), -f["count_in_this_file"]),
    )

    # ----- KPI cards -----
    section(f"Investigation · {html.escape(data['file'])}")
    k1, k2, k3, k4 = st.columns(4)
    kpi(k1, "Total errors", data["total_errors"], "#6366F1")
    kpi(k2, "Unique failures", data["unique_failures"], "#06B6D4")
    kpi(k3, "Recurring", sum(1 for f in failures if f["count_in_this_file"] > 1), "#A855F7")
    kpi(k4, "Critical", sum(1 for f in failures if f["level"] in ("CRITICAL", "FATAL")), "#EF4444")

    if not failures:
        st.success("No errors found in this log. Everything looks healthy!", icon="🎉")
        st.stop()

    # ----- charts -----
    df = pd.DataFrame(failures)
    c1, c2 = st.columns([3, 2])
    with c1:
        section("Failures by occurrence")
        fig = px.bar(df.sort_values("count_in_this_file"), x="count_in_this_file", y="pattern",
                     orientation="h", color="level", color_discrete_map=SEVERITY_COLORS,
                     labels={"count_in_this_file": "Occurrences", "pattern": ""})
        st.plotly_chart(style_chart(fig), width="stretch")
    with c2:
        section("By category")
        cat = df.groupby("category", as_index=False)["count_in_this_file"].sum()
        fig = px.pie(cat, names="category", values="count_in_this_file", hole=0.6,
                     color="category", color_discrete_map=CATEGORY_COLORS)
        fig.update_traces(textinfo="label+percent")
        st.plotly_chart(style_chart(fig), width="stretch")

    # ----- incident cards -----
    section("Incidents")
    for f in failures:
        count = f["count_in_this_file"]
        badges = badge(f["level"], SEVERITY_COLORS.get(f["level"], "#6B7280"))
        badges += badge(f["category"], CATEGORY_COLORS.get(f["category"], "#6B7280"))
        if count > 1:
            badges += badge(f"🔁 RECURRING ×{count}", "#7C3AED")

        with st.container(border=True):
            st.markdown(
                f'{badges}<div class="pattern">{html.escape(f["pattern"])}</div>'
                f'<div class="muted">{html.escape(f["service"])} · '
                f'confidence: {f["confidence"]} · analyzed by: {f["analyzed_by"]} · '
                f'ID: {f["id"]}</div>',
                unsafe_allow_html=True,
            )
            st.write("")
            a, b, c = st.columns(3)
            with a:
                st.markdown("**🧠 Root cause**")
                st.write(f["root_cause"])
            with b:
                st.markdown("**🛠️ Suggested fix**")
                st.write(f["suggested_fix"])
            with c:
                st.markdown("**🛡️ Prevention**")
                st.write(f.get("prevention", "—"))

            report = get_report(f["id"])
            if report:
                d1, d2 = st.columns([1, 3])
                d1.download_button("⬇️ Download report", report,
                                   file_name=f"incident_{f['id']}.md",
                                   key=f"dl_{f['id']}", width="stretch")
                with d2.expander("📄 View full incident report"):
                    st.markdown(report)


# ======================= TAB 2: HISTORY =======================
with tab_history:
    try:
        history = requests.get(f"{API_URL}/failures", timeout=10).json()
    except requests.exceptions.RequestException:
        history = []

    if not history:
        st.info("No failures stored yet. Analyze a log file first.", icon="📭")
        st.stop()

    hdf = pd.DataFrame(history)

    # ----- KPIs -----
    h1, h2, h3 = st.columns(3)
    kpi(h1, "Known failures", len(hdf), "#6366F1")
    kpi(h2, "Total occurrences", int(hdf["total_count"].sum()), "#06B6D4")
    kpi(h3, "Seen in 2+ uploads", int((hdf["runs_seen"] > 1).sum()), "#A855F7")

    # ----- filters -----
    section("Filter")
    f1, f2, f3 = st.columns([2, 3, 1], vertical_alignment="bottom")
    services = f1.multiselect("Service", sorted(hdf["service"].unique()))
    search = f2.text_input("Search", placeholder="e.g. timeout, NullPointer...")
    only_recurring = f3.checkbox("Recurring only")

    view = hdf.copy()
    if services:
        view = view[view["service"].isin(services)]
    if search:
        view = view[view["pattern"].str.contains(search, case=False)]
    if only_recurring:
        view = view[view["runs_seen"] > 1]

    # ----- table -----
    section(f"Failures ({len(view)})")
    st.dataframe(
        view[["level", "service", "pattern", "total_count", "runs_seen",
              "first_seen", "last_seen", "fingerprint"]],
        hide_index=True,
        width="stretch",
        column_config={
            "level": "Severity",
            "service": "Service",
            "pattern": st.column_config.TextColumn("Failure", width="large"),
            "total_count": st.column_config.ProgressColumn(
                "Occurrences", format="%d", min_value=0,
                max_value=int(hdf["total_count"].max())),
            "runs_seen": "Uploads",
            "first_seen": "First seen",
            "last_seen": "Last seen",
            "fingerprint": "ID",
        },
    )

    # ----- report viewer -----
    if len(view):
        section("Incident report")
        options = {f"{r.service} — {r.pattern}": r.fingerprint for r in view.itertuples()}
        choice = st.selectbox("Select a failure", list(options.keys()))
        report = get_report(options[choice])
        if report:
            st.download_button("⬇️ Download report", report,
                               file_name=f"incident_{options[choice]}.md")
            with st.container(border=True):
                st.markdown(report)
        else:
            st.warning("No report file found for this failure. Re-analyze the log to create it.")