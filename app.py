
import io
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
DEFAULT_DATA = APP_DIR / "data" / "fatigue_shift_registry.csv"

REQUIRED = [
    "record_id","worker_code","shift_date","shift_type","shift_start","shift_end",
    "consecutive_night_shifts","sleep_hours_24h","commute_minutes","workload_score",
    "shift_duration_hours","overtime_hours","rest_hours_before_shift",
    "days_since_last_rest_day","support_status"
]

st.set_page_config(
    page_title="NightShift Local",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------- Light UI ----------
st.markdown("""
<style>
:root {
    --ink:#172033;
    --muted:#657087;
    --line:#e5eaf1;
    --panel:#ffffff;
    --bg:#f6f8fb;
    --accent:#3559d6;
    --accent2:#6847d9;
    --soft:#eef3ff;
}
.stApp { background:var(--bg); color:var(--ink); }
[data-testid="stSidebar"] { background:#ffffff; border-right:1px solid var(--line); }
[data-testid="stHeader"] { background:rgba(246,248,251,.92); }
.block-container { max-width:1450px; padding-top:1.4rem; }
h1,h2,h3,h4,p,label,span,div { color:var(--ink); }
.hero {
    background:linear-gradient(135deg,#ffffff 0%,#eef3ff 60%,#f7f3ff 100%);
    border:1px solid var(--line); border-radius:22px; padding:28px 30px;
    box-shadow:0 8px 28px rgba(20,35,70,.06);
}
.eyebrow { font-size:.78rem; font-weight:800; letter-spacing:.12em; color:#52617a; }
.hero-title { font-size:2.35rem; font-weight:850; margin:5px 0 6px; }
.hero-sub { color:var(--muted); font-size:1rem; max-width:920px; }
.pill {
    display:inline-block; padding:6px 11px; border-radius:999px;
    background:#fff; border:1px solid #dfe5ee; margin-right:6px;
    font-size:.78rem; font-weight:700; color:#3b465b;
}
.card {
    background:#fff; border:1px solid var(--line); border-radius:18px;
    padding:18px; box-shadow:0 5px 18px rgba(20,35,70,.04);
}
.metric {
    background:#fff; border:1px solid var(--line); border-radius:16px;
    padding:17px 18px; min-height:108px;
}
.metric-label { color:var(--muted); font-size:.78rem; font-weight:700; text-transform:uppercase; letter-spacing:.06em; }
.metric-value { font-size:1.8rem; font-weight:850; margin-top:7px; }
.metric-note { color:var(--muted); font-size:.78rem; margin-top:2px; }
.section { margin-top:22px; margin-bottom:10px; font-size:1.08rem; font-weight:850; }
.notice {
    background:#fff9e9; border:1px solid #f1dfad; border-radius:14px;
    padding:13px 16px; color:#624d16;
}
.small { color:var(--muted); font-size:.84rem; }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:14px; overflow:hidden; }
button[kind="primary"] { border-radius:10px; }
</style>
""", unsafe_allow_html=True)

def validate(frame):
    missing = [c for c in REQUIRED if c not in frame.columns]
    return missing

def clamp(x, lo=0, hi=100):
    return max(lo, min(hi, float(x)))

def score_row(r):
    # Transparent operational screening only; not a medical diagnosis.
    factors = {}
    factors["Sleep deficit"] = clamp((8.0 - float(r["sleep_hours_24h"])) / 8.0 * 24)
    factors["Consecutive nights"] = clamp(float(r["consecutive_night_shifts"]) / 7 * 18)
    factors["Commute burden"] = clamp(float(r["commute_minutes"]) / 60 * 10)
    factors["Workload"] = clamp(float(r["workload_score"]) / 10 * 14)
    factors["Shift duration"] = clamp(max(0, float(r["shift_duration_hours"]) - 8) / 4 * 10)
    factors["Overtime"] = clamp(float(r["overtime_hours"]) / 16 * 7)
    rest = float(r["rest_hours_before_shift"])
    factors["Short rest"] = clamp(max(0, 12 - rest) / 12 * 9)
    factors["Rest-day gap"] = clamp(float(r["days_since_last_rest_day"]) / 14 * 8)
    score = clamp(sum(factors.values()))
    if score < 25:
        level = "Routine"
    elif score < 50:
        level = "Watch"
    elif score < 75:
        level = "High Attention"
    else:
        level = "Urgent Review"
    return round(score,1), level, factors

def enrich(frame):
    out = frame.copy()
    results = out.apply(score_row, axis=1, result_type="expand")
    results.columns = ["fatigue_score","priority_level","factor_map"]
    out = pd.concat([out, results], axis=1)
    out["shift_date"] = pd.to_datetime(out["shift_date"], errors="coerce")
    out["score_band"] = pd.cut(
        out["fatigue_score"], [-1,25,50,75,101],
        labels=["Routine","Watch","High Attention","Urgent Review"]
    ).astype(str)
    return out

@st.cache_data
def load_default():
    return pd.read_csv(DEFAULT_DATA)

# ---------- Header ----------
st.markdown("""
<div class="hero">
<div class="eyebrow">LOCAL-FIRST · EXPLAINABLE · HUMAN REVIEW</div>
<div class="hero-title">🌙 NightShift Local</div>
<div class="hero-sub">Night-shift fatigue risk assistant for screening schedule, sleep, commute, workload and recovery signals using transparent local rules.</div>
<div style="margin-top:14px">
<span class="pill">100% LOCAL</span>
<span class="pill">NO EXTERNAL APIs</span>
<span class="pill">ANONYMIZED RECORDS</span>
<span class="pill">EXPLAINABLE SCORING</span>
</div>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="notice" style="margin-top:16px">
<strong>Safety notice:</strong> Scores are screening signals for human review. They do not diagnose fatigue, determine fitness for duty, or replace occupational-health advice, worker self-report, rest policies, scheduling controls, or emergency procedures. Do not use the system to make disciplinary or employment decisions.
</div>
""", unsafe_allow_html=True)

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("### Workspace")
    review_date = st.date_input("Review date", value=pd.Timestamp.today().date())
    uploaded = st.file_uploader("Replace local shift registry", type=["csv"])
    st.caption("200MB per file • CSV • processed locally")
    st.divider()
    st.markdown("### Privacy")
    st.success("No external APIs\n\nLocal CSV processing only.")
    st.caption("Use synthetic, anonymized, or appropriately authorized records.")

if uploaded is not None:
    try:
        data = pd.read_csv(uploaded)
        missing = validate(data)
        if missing:
            st.error("Missing required columns: " + ", ".join(missing))
            st.stop()
    except Exception as e:
        st.error(f"Could not read CSV: {e}")
        st.stop()
else:
    data = load_default()

df = enrich(data)

# ---------- KPI strip ----------
total = len(df)
night = int((df["shift_type"].astype(str).str.lower()=="night").sum())
urgent = int((df["priority_level"]=="Urgent Review").sum())
high = int((df["priority_level"]=="High Attention").sum())
avg = float(df["fatigue_score"].mean()) if total else 0

st.markdown('<div class="section">Command Center</div>', unsafe_allow_html=True)
k1,k2,k3,k4,k5 = st.columns(5)
metrics = [
    ("SHIFT RECORDS", f"{total:,}", "locally loaded"),
    ("NIGHT SHIFTS", f"{night:,}", "schedule exposure"),
    ("AVG SCORE", f"{avg:.1f}", "0–100 screening"),
    ("HIGH ATTENTION", f"{high:,}", "human review"),
    ("URGENT REVIEW", f"{urgent:,}", "priority queue"),
]
for col,(a,b,c) in zip([k1,k2,k3,k4,k5],metrics):
    col.markdown(f'<div class="metric"><div class="metric-label">{a}</div><div class="metric-value">{b}</div><div class="metric-note">{c}</div></div>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Overview","Priority Queue","Shift Explorer","Analytics","Data Lab"
])

# ---------- Overview ----------
with tab1:
    c1,c2 = st.columns([1.35,1])
    with c1:
        chart = px.bar(
            df["priority_level"].value_counts().reindex(
                ["Routine","Watch","High Attention","Urgent Review"], fill_value=0
            ).reset_index(),
            x="priority_level", y="count",
            title="Follow-up priority distribution",
            labels={"priority_level":"","count":"Records"}
        )
        chart.update_layout(template="plotly_white", margin=dict(l=10,r=10,t=55,b=10))
        st.plotly_chart(chart, use_container_width=True)
    with c2:
        night_df = df[df["shift_type"].str.lower()=="night"].copy()
        if len(night_df):
            chart2 = px.scatter(
                night_df, x="sleep_hours_24h", y="fatigue_score",
                size="workload_score", hover_name="record_id",
                color="priority_level",
                title="Sleep vs screening score",
                labels={"sleep_hours_24h":"Sleep hours (24h)","fatigue_score":"Score"}
            )
            chart2.update_layout(template="plotly_white", margin=dict(l=10,r=10,t=55,b=10))
            st.plotly_chart(chart2, use_container_width=True)
        else:
            st.info("No night-shift records in the current dataset.")
    st.markdown('<div class="section">Key signals</div>', unsafe_allow_html=True)
    signal_cols = ["sleep_hours_24h","consecutive_night_shifts","commute_minutes","workload_score","rest_hours_before_shift"]
    summary = pd.DataFrame({
        "Signal": ["Average sleep","Avg consecutive nights","Average commute","Average workload","Average pre-shift rest"],
        "Value": [
            f"{df['sleep_hours_24h'].mean():.1f} h",
            f"{df['consecutive_night_shifts'].mean():.1f}",
            f"{df['commute_minutes'].mean():.0f} min",
            f"{df['workload_score'].mean():.1f}/10",
            f"{df['rest_hours_before_shift'].mean():.1f} h"
        ]
    })
    st.dataframe(summary, use_container_width=True, hide_index=True)

# ---------- Priority Queue ----------
with tab2:
    st.markdown('<div class="section">Human Review Queue</div>', unsafe_allow_html=True)
    threshold = st.slider("Minimum screening score", 0, 100, 50)
    q = df[df["fatigue_score"] >= threshold].sort_values("fatigue_score", ascending=False)
    show_cols = [
        "record_id","worker_code","shift_date","shift_type","fatigue_score",
        "priority_level","consecutive_night_shifts","sleep_hours_24h",
        "commute_minutes","workload_score","rest_hours_before_shift","support_status"
    ]
    st.dataframe(q[show_cols], use_container_width=True, hide_index=True)
    export = q[show_cols].to_csv(index=False).encode("utf-8")
    st.download_button("Download priority queue CSV", export, "fatigue_priority_queue.csv", "text/csv")

# ---------- Explorer ----------
with tab3:
    st.markdown('<div class="section">Shift Explorer</div>', unsafe_allow_html=True)
    selected = st.selectbox("Select anonymized record", df["record_id"].tolist())
    r = df[df["record_id"]==selected].iloc[0]
    score, level, factors = score_row(r)
    a,b,c = st.columns(3)
    a.metric("Screening score", f"{score:.1f}/100")
    b.metric("Priority", level)
    c.metric("Shift type", str(r["shift_type"]))
    left,right = st.columns([1,1])
    with left:
        st.markdown("#### Schedule & recovery")
        st.write(f"**Shift date:** {r['shift_date'].date() if pd.notna(r['shift_date']) else '—'}")
        st.write(f"**Shift:** {r['shift_start']} – {r['shift_end']}")
        st.write(f"**Consecutive night shifts:** {r['consecutive_night_shifts']}")
        st.write(f"**Sleep in prior 24h:** {r['sleep_hours_24h']} hours")
        st.write(f"**Rest before shift:** {r['rest_hours_before_shift']} hours")
        st.write(f"**Days since last rest day:** {r['days_since_last_rest_day']}")
    with right:
        st.markdown("#### Operational signals")
        st.write(f"**Commute:** {r['commute_minutes']} minutes")
        st.write(f"**Workload:** {r['workload_score']}/10")
        st.write(f"**Shift duration:** {r['shift_duration_hours']} hours")
        st.write(f"**Overtime:** {r['overtime_hours']} hours")
        st.write(f"**Support status:** {r['support_status']}")
    st.markdown("#### Factor explanation")
    fac = pd.DataFrame({"Factor": list(factors.keys()), "Contribution": list(factors.values())})
    st.plotly_chart(px.bar(fac, x="Contribution", y="Factor", orientation="h", title="Screening contribution by factor").update_layout(template="plotly_white"), use_container_width=True)

# ---------- Analytics ----------
with tab4:
    c1,c2 = st.columns(2)
    with c1:
        by_type = df.groupby("shift_type", as_index=False)["fatigue_score"].mean()
        st.plotly_chart(px.bar(by_type, x="shift_type", y="fatigue_score", title="Average score by shift type").update_layout(template="plotly_white"), use_container_width=True)
    with c2:
        by_sleep = df.assign(sleep_bucket=pd.cut(df["sleep_hours_24h"], [0,5,6,7,8,20], labels=["<5","5–6","6–7","7–8","8+"])).groupby("sleep_bucket", observed=False, as_index=False)["fatigue_score"].mean()
        st.plotly_chart(px.line(by_sleep, x="sleep_bucket", y="fatigue_score", markers=True, title="Average score by sleep band").update_layout(template="plotly_white"), use_container_width=True)
    c3,c4 = st.columns(2)
    with c3:
        st.plotly_chart(px.scatter(df, x="commute_minutes", y="fatigue_score", color="priority_level", hover_name="record_id", title="Commute burden vs score").update_layout(template="plotly_white"), use_container_width=True)
    with c4:
        st.plotly_chart(px.scatter(df, x="consecutive_night_shifts", y="fatigue_score", size="workload_score", color="priority_level", hover_name="record_id", title="Consecutive nights vs score").update_layout(template="plotly_white"), use_container_width=True)

# ---------- Data Lab ----------
with tab5:
    st.markdown('<div class="section">Local Data Lab</div>', unsafe_allow_html=True)
    st.write(f"Loaded **{len(df):,}** records and **{len(df.columns):,}** fields.")
    st.dataframe(df.drop(columns=["factor_map"]), use_container_width=True, hide_index=True)
    export_all = df.drop(columns=["factor_map"]).to_csv(index=False).encode("utf-8")
    st.download_button("Download scored registry CSV", export_all, "fatigue_scored_registry.csv", "text/csv")
    st.markdown("#### Required columns")
    st.code(", ".join(REQUIRED))
    st.markdown("#### Validation")
    bad = validate(data)
    if bad:
        st.error("Missing: " + ", ".join(bad))
    else:
        st.success("Schema validation passed. All required columns are present.")

st.markdown("---")
st.caption("NightShift Local • 100% local processing • No external APIs • Synthetic demonstration data • Operational fatigue-risk screening, not medical or fitness-for-duty determination.")
