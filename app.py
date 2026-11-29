import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import flag_peaks, hotspot_zones
from data import (BASE_LAT, BASE_LON, CATEGORIES, LOCATIONS, SEVERITY_ORDER,
                  add_report, load_data, update_status, STATUS_ORDER)

st.set_page_config(page_title="SafeCHRIST", page_icon="🛡️", layout="wide",
                   initial_sidebar_state="expanded")

INK, MUTED, LINE = "#E8EDF5", "#93A1B5", "#26324A"
BG, CARD, TRACK, GRID = "#0D1422", "#151F33", "#263249", "#1F2A40"
BLUE, BLUE_DARK, BLUE_SOFT = "#338ced", "#6aabf1", "#2A4A78"
SEV_COLORS = {"Low": "#9AA5B4", "Medium": "#fbb315", "High": "#f18a59", "Critical": "#dc3c3d"}
SEV_DOT = {"Low": "⚪", "Medium": "🟡", "High": "🟠", "Critical": "🔴"}
HEAT = [[0, "#16233A"], [0.5, "#2370cd"], [1, "#9dc8f7"]]
HEAT_VIOLET = [[0, "#1A1A33"], [0.5, "#6a4ce2"], [1, "#c9bff8"]]
HEAT_WARM = [[0, "#3A2A12"], [0.5, "#e76624"], [1, "#ffd27a"]]
ORANGE, VIOLET, TEAL, GREEN, RED = "#f47230", "#9887ef", "#00c4a0", "#2fd05a", "#eb6263"
GROUP_COLORS = {"Safety": BLUE, "Facility": ORANGE}
CAT = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stApp {{ font-family: 'Inter', sans-serif; }}
.stApp {{ background: {BG}; color: {INK}; }}
#MainMenu, footer, header [data-testid="stToolbar"] {{ visibility: hidden; }}
.block-container {{ padding-top: 3.2rem; padding-bottom: 2rem; max-width: 1180px; }}
section[data-testid="stSidebar"] {{ background: {CARD}; border-right: 1px solid {LINE}; }}
section[data-testid="stSidebar"] h3 {{ font-size: .72rem; letter-spacing: .08em; text-transform: uppercase; color: {MUTED}; margin-top: .6rem; }}

.hero {{ background: linear-gradient(115deg, #0e3d7e 0%, #257de0 52%, #6a4ce2 100%); color: #fff; border-radius: 18px;
        padding: 26px 32px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 22px; }}
.hero h1 {{ font-size: 1.7rem; font-weight: 700; margin: 0; padding: 0; color: #fff; letter-spacing: -.02em; }}
.hero p {{ margin: 4px 0 0; opacity: .85; font-size: .92rem; }}
.pill {{ background: rgba(255,255,255,.16); padding: 7px 14px; border-radius: 999px; font-size: .8rem; font-weight: 500; white-space: nowrap; }}
.pill b {{ color: #6df0a0; }}

.kpi {{ background: {CARD}; color: {INK}; border-radius: 16px; padding: 18px 22px; border-top: 4px solid var(--c, #257de0); box-shadow: 0 6px 24px rgba(0,0,0,.35);
        display: flex; justify-content: space-between; align-items: center; }}
.chip {{ width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center; font-size: 1.3rem; }}
.kpi-l {{ font-size: .78rem; color: {MUTED}; font-weight: 500; }}
.kpi-v {{ font-size: 2.1rem; font-weight: 700; letter-spacing: -.02em; line-height: 1.15; margin: 2px 0; }}
.kpi-s {{ font-size: .78rem; color: {MUTED}; }}
.kpi-s .up {{ color: #ff7a7b; font-weight: 600; }} .kpi-s .down {{ color: #3ddc6e; font-weight: 600; }}

div[data-testid="stVerticalBlockBorderWrapper"] {{ background: {CARD}; border: 1px solid {LINE} !important; border-radius: 16px; padding: 6px 8px;
        box-shadow: 0 6px 24px rgba(0,0,0,.30); }}
.gap {{ height: 18px; }}
div[data-testid="stTabs"] button {{ font-weight: 500; }}
.ct .dot {{ display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:8px; background: var(--c); }}
.ct {{ font-weight: 600; font-size: 1rem; margin: 0; color: {INK}; }}
.cs {{ font-size: .8rem; color: {MUTED}; margin: 0 0 6px; }}

.zone-top {{ background: #2B1B24; border: 1px solid #5A2D36; border-radius: 14px; padding: 14px 16px; margin-bottom: 12px; }}
.zone-top .l {{ font-size: .72rem; color: #ff8f90; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; }}
.zone-top .n {{ font-size: 1.25rem; font-weight: 700; margin: 2px 0; }}
.zone-top .s {{ font-size: .8rem; color: {MUTED}; }}
.row {{ display: flex; align-items: center; gap: 10px; font-size: .85rem; margin: 9px 0; }}
.row .lab {{ width: 130px; color: {INK}; }} .row .num {{ width: 28px; text-align: right; font-weight: 600; }}
.row .bar {{ flex: 1; height: 8px; background: {TRACK}; border-radius: 99px; overflow: hidden; }}
.row .bar i {{ display: block; height: 100%; border-radius: 99px; }}
.sla {{ font-size: 3.4rem; font-weight: 700; letter-spacing: -.03em; color: #3ddc6e; line-height: 1; }}
button[kind="primary"] {{ border-radius: 10px; }}
</style>
""", unsafe_allow_html=True)

st.sidebar.markdown("## 🛡️ SafeCHRIST")
st.sidebar.caption("Anonymous campus safety & facility reporting")
st.sidebar.markdown("### Filters")
RANGES = {"7 days": 7, "30 days": 30, "90 days": 90}
st.sidebar.segmented_control("Period", list(RANGES), default="30 days", key="f_range", label_visibility="collapsed")
st.sidebar.multiselect("Category", list(CATEGORIES), key="f_cat", placeholder="All categories")
st.sidebar.multiselect("Severity", SEVERITY_ORDER, key="f_sev", placeholder="All severities")

with st.sidebar.expander("⚙️ Settings"):
    live = st.toggle("Auto-refresh", value=True, key="live")
    interval = st.select_slider("Every (seconds)", [5, 10, 30, 60], value=10, key="interval")
    k_zones = st.slider("Risk zones (K-Means)", 2, 6, 4, key="k_zones")
    z_peak = st.slider("Peak threshold (z)", 0.5, 3.0, 1.0, 0.25, key="z_peak")
    sla_hrs = st.number_input("Resolution target (hrs)", 1, 240, 48, key="sla")

with st.sidebar.expander("🛠️ Admin & demo"):
    _open = load_data()
    _open = _open[_open["status"] != "Resolved"].sort_values("reported_at", ascending=False)
    if len(_open):
        rid = st.selectbox("Incident ID", _open["id"], key="adm_id")
        new = st.selectbox("New status", STATUS_ORDER, index=1, key="adm_status")
        if st.button("Update status", use_container_width=True):
            update_status(rid, new)
            st.rerun()
    st.divider()
    if st.button("Simulate incoming report", use_container_width=True):
        rng = np.random.default_rng()
        cat, loc = str(rng.choice(list(CATEGORIES))), str(rng.choice(list(LOCATIONS)))
        sev = str(rng.choice(SEVERITY_ORDER, p=[.3, .35, .25, .1]))
        add_report(cat, loc, sev, f"[simulated] {cat} near {loc}")


def apply_filters(df):
    s = st.session_state
    days = RANGES.get(s.get("f_range") or "30 days", 30)
    df = df[df["reported_at"] >= pd.Timestamp.now() - pd.Timedelta(days=days)]
    if s["f_cat"]:
        df = df[df["category"].isin(s["f_cat"])]
    if s["f_sev"]:
        df = df[df["severity"].isin(s["f_sev"])]
    return df


def ago(ts):
    m = int((pd.Timestamp.now() - ts).total_seconds() // 60)
    return f"{m} min ago" if m < 60 else f"{m // 60} h ago" if m < 1440 else f"{m // 1440} d ago"


def title(t, sub="", color=BLUE):
    st.markdown(f'<p class="ct" style="--c:{color}"><span class="dot"></span>{t}</p><p class="cs">{sub}</p>',
                unsafe_allow_html=True)


def gap():
    st.markdown('<div class="gap"></div>', unsafe_allow_html=True)


def style(fig, h=300, legend=False, hbar=False):
    fig.update_layout(height=h, margin=dict(l=0, r=0, t=6, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", showlegend=legend,
                      font=dict(family="Inter, sans-serif", size=12, color=MUTED),
                      hoverlabel=dict(bgcolor=CARD, bordercolor=LINE, font_size=12, font_color=INK),
                      legend=dict(orientation="h", y=1.12, x=0, title=None))
    fig.update_xaxes(showgrid=hbar, gridcolor=GRID, zeroline=False, ticks="", linecolor=LINE, title=None)
    fig.update_yaxes(showgrid=not hbar, gridcolor=GRID, zeroline=False, ticks="", title=None)
    fig.update_traces(marker_cornerradius=5, selector=dict(type="bar"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def kpi(col, label, value, sub, icon, tint, color):
    col.markdown(f'<div class="kpi" style="--c:{color}"><div><div class="kpi-l">{label}</div><div class="kpi-v">{value}</div>'
                 f'<div class="kpi-s">{sub}</div></div><div class="chip" style="background:{tint}">{icon}</div></div>',
                 unsafe_allow_html=True)


def dashboard():
    full = load_data()
    df = apply_filters(full)
    active = df[df["status"] != "Resolved"]
    resolved = df[df["status"] == "Resolved"]
    sla = st.session_state["sla"]

    st.markdown(f'<div class="hero"><div><h1>SafeCHRIST</h1><p>Live campus safety &amp; facility monitor · '
                f'CHRIST University</p></div><div class="pill"><b>●</b> LIVE · {pd.Timestamp.now():%H:%M:%S}</div></div>',
                unsafe_allow_html=True)

    today = pd.Timestamp.now().normalize()
    n_today = int((full["reported_at"] >= today).sum())
    n_yday = int(((full["reported_at"] >= today - pd.Timedelta(days=1)) & (full["reported_at"] < today)).sum())
    diff = n_today - n_yday
    delta = (f'<span class="{"up" if diff > 0 else "down"}">{"▲" if diff > 0 else "▼"} {abs(diff)}</span> vs yesterday'
             if diff else "same as yesterday")
    avg = resolved["resolution_hrs"].mean()
    within = float((resolved["resolution_hrs"] <= sla).mean() * 100) if len(resolved) else 0
    c = st.columns(4, gap="medium")
    kpi(c[0], "Active incidents", len(active), f'{int(active["severity"].isin(["Critical", "High"]).sum())} critical or high', "🚨", "rgba(235,98,99,.18)", RED)
    kpi(c[1], "Active accidents", int((active["category"] == "Accident").sum()), "need response", "🚑", "rgba(244,114,48,.18)", ORANGE)
    kpi(c[2], "Reports today", n_today, delta, "📝", "rgba(51,140,237,.18)", BLUE)
    kpi(c[3], "Avg resolution", f"{avg:.0f} h" if pd.notna(avg) else "–", f"{within:.0f}% within {sla} h", "⏱️", "rgba(47,208,90,.18)", GREEN)
    gap()

    t1, t2, t3, t4 = st.tabs(["Overview", "Insights", "Performance", "Explore"])

    with t1:
        gap()
        zones = hotspot_zones(df, st.session_state["k_zones"])
        left, right = st.columns([5, 3], gap="large")
        with left, st.container(border=True):
            title("Hotspot map", "Numbered circles are K-Means risk zones", RED)
            mode = st.segmented_control("Layer", ["Incidents", "Heatmap"], default="Incidents",
                                        key="map_mode", label_visibility="collapsed")
            if len(df) < 5:
                st.info("Not enough incidents for these filters.")
            else:
                common = dict(lat="lat", lon="lon", zoom=15.4, center=dict(lat=BASE_LAT, lon=BASE_LON),
                              map_style="carto-darkmatter")
                if mode == "Heatmap":
                    fig = px.density_map(df, z="sev_score", radius=26, color_continuous_scale=HEAT_WARM, **common)
                    fig.update_layout(coloraxis_showscale=False)
                else:
                    fig = px.scatter_map(df, color="severity", hover_name="category",
                                         hover_data={"location": True, "status": True, "lat": False, "lon": False},
                                         color_discrete_map=SEV_COLORS, category_orders={"severity": SEVERITY_ORDER},
                                         opacity=0.8, **common)
                    fig.update_traces(marker=dict(size=9))
                fig.add_trace(go.Scattermap(lat=zones["lat"], lon=zones["lon"], mode="markers+text",
                                            marker=dict(size=30, color="#6a4ce2", opacity=.95), text=zones["zone"].str[-1],
                                            textfont=dict(color="white", size=13), name="Risk zone", showlegend=False,
                                            customdata=zones[["near", "incidents", "risk_score"]],
                                            hovertemplate="%{text}: near %{customdata[0]}<br>%{customdata[1]} incidents · risk %{customdata[2]}<extra></extra>"))
                fig.update_layout(legend=dict(orientation="h", y=0.02, x=0.01, bgcolor="rgba(21,31,51,.9)", font=dict(color=INK)))
                style(fig, 440, legend=(mode != "Heatmap"))

        with right:
            if len(zones):
                top = zones.iloc[0]
                st.markdown(f'<div class="zone-top"><div class="l">Highest-risk zone</div><div class="n">{top["near"]}</div>'
                            f'<div class="s">{top["incidents"]} incidents · risk score {top["risk_score"]}</div></div>',
                            unsafe_allow_html=True)
            with st.container(border=True):
                title("Active by severity", "Open incidents right now", ORANGE)
                cnt = active["severity"].value_counts().reindex(SEVERITY_ORDER[::-1], fill_value=0)
                mx = max(int(cnt.max()), 1)
                st.markdown("".join(
                    f'<div class="row"><div class="lab">{SEV_DOT[s]} {s}</div>'
                    f'<div class="bar"><i style="width:{v / mx * 100:.0f}%;background:{SEV_COLORS[s]}"></i></div>'
                    f'<div class="num">{v}</div></div>' for s, v in cnt.items()), unsafe_allow_html=True)
        gap()
        with st.container(border=True):
            title("Needs attention", "Top open incidents, most severe first", RED)
            show = active.sort_values(["sev_score", "reported_at"], ascending=[False, False]).head(5).copy()
            show["When"] = show["reported_at"].map(ago)
            show["Severity"] = show["severity"].map(lambda s: f"{SEV_DOT[s]} {s}")
            show = show.rename(columns={"category": "Incident", "location": "Where", "status": "Status"})
            st.dataframe(show[["When", "Incident", "Where", "Severity", "Status"]], hide_index=True,
                         width="stretch", height=213)

    with t2:
        gap()
        c1, c2 = st.columns(2, gap="large")
        hourly = df.groupby("hour").size().reindex(range(24), fill_value=0)
        peak, thr = flag_peaks(hourly, st.session_state["z_peak"])
        with c1, st.container(border=True):
            peaks = ", ".join(f"{h:02d}:00" for h in hourly.index[peak]) or "none"
            title("When incidents happen", f"Orange bars = peak hours ({peaks})", ORANGE)
            fig = go.Figure(go.Bar(x=hourly.index, y=hourly.values, marker_color=np.where(peak, ORANGE, BLUE_SOFT),
                                   hovertemplate="%{x}:00 · %{y} incidents<extra></extra>"))
            fig.add_hline(y=thr, line_dash="dot", line_color=MUTED)
            fig.update_xaxes(dtick=3)
            style(fig, 290)
        with c2, st.container(border=True):
            title("What is being reported", "Safety (blue) vs facility (orange) issues", VIOLET)
            cat = df["category"].value_counts().sort_values().reset_index()
            cat.columns = ["category", "count"]
            cat["group"] = cat["category"].map(CATEGORIES)
            style(px.bar(cat, x="count", y="category", orientation="h", color="group", color_discrete_map=GROUP_COLORS), 290, hbar=True)
        gap()
        with st.container(border=True):
            title("Dig deeper", "Switch the view below", TEAL)
            view = st.segmented_control("View", ["Weekday × hour", "Daily trend", "By location"],
                                        default="Weekday × hour", key="insight_view", label_visibility="collapsed")
            if view == "Daily trend":
                daily = df.groupby("date").size().asfreq("D", fill_value=0)
                fig = go.Figure([go.Bar(x=daily.index, y=daily.values, name="Daily", marker_color=BLUE_SOFT),
                                 go.Scatter(x=daily.index, y=daily.rolling(7, min_periods=1).mean(), name="7-day average",
                                            line=dict(color=VIOLET, width=2.5))])
                style(fig, 280, legend=True)
            elif view == "By location":
                loc = df["location"].value_counts().sort_values().reset_index()
                loc.columns = ["location", "count"]
                style(px.bar(loc, x="count", y="location", orientation="h", color_discrete_sequence=[TEAL]), 340, hbar=True)
            else:
                order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                heat = df.pivot_table(index="weekday", columns="hour", values="id", aggfunc="count", fill_value=0)
                heat = heat.reindex(index=order, columns=range(24), fill_value=0)
                heat.index = [d[:3] for d in order]
                fig = px.imshow(heat, aspect="auto", color_continuous_scale=HEAT_VIOLET)
                fig.update_traces(xgap=2, ygap=2, hovertemplate="%{y} %{x}:00 · %{z} incidents<extra></extra>")
                fig.update_layout(coloraxis_showscale=False)
                fig.update_xaxes(dtick=3)
                style(fig, 280)

    with t3:
        gap()
        if resolved.empty:
            st.info("No resolved incidents for these filters.")
        else:
            c1, c2 = st.columns([2, 3], gap="large")
            with c1, st.container(border=True):
                title("Resolved on time", f"Within the {sla}-hour target", GREEN)
                st.markdown(f'<div class="sla">{within:.0f}%</div><div class="row" style="margin-top:14px"><div class="bar">'
                            f'<i style="width:{within:.0f}%;background:linear-gradient(90deg,{TEAL},{GREEN})"></i></div></div>', unsafe_allow_html=True)
                slow = resolved.sort_values("resolution_hrs", ascending=False).iloc[0]
                st.caption(f"Slowest: {slow['category']} at {slow['location']} ({slow['resolution_hrs']:.0f} h)")
            with c2, st.container(border=True):
                title("Average resolution time", "Hours, by category", BLUE)
                byc = resolved.groupby("category")["resolution_hrs"].mean().sort_values().reset_index()
                byc["group"] = byc["category"].map(CATEGORIES)
                fig = px.bar(byc, x="resolution_hrs", y="category", orientation="h", color="group", color_discrete_map=GROUP_COLORS)
                fig.add_vline(x=sla, line_dash="dot", line_color=MUTED, annotation_text=f"{sla} h target")
                style(fig, 290, hbar=True)
            gap()
            with st.container(border=True):
                title("Facility issues", "Latest broken lights, leaks, furniture and lift faults", ORANGE)
                fac = df[df["group"] == "Facility"].sort_values("reported_at", ascending=False).head(5).copy()
                fac["When"] = fac["reported_at"].map(ago)
                fac = fac.rename(columns={"category": "Issue", "location": "Where", "status": "Status"})
                st.dataframe(fac[["When", "Issue", "Where", "Status"]], hide_index=True, width="stretch", height=213)
                st.download_button("Download all data (CSV)", df.to_csv(index=False).encode(),
                                   "safechrist_incidents.csv", "text/csv")

    with t4:
        gap()
        captions = {
            "Donut": "Share of incidents by category (top 5, rest grouped as Other)",
            "Treemap": "Box size is the number of incidents: location, then category",
            "Sunburst": "Safety or facility, then category, then severity",
            "Stacked bars": "Severity mix inside each category",
            "Area": "Daily incidents, safety versus facility",
            "Box plot": "Spread of resolution times (hours) per category",
            "Histogram": "How long resolved incidents took",
            "Polar clock": "Incidents around a 24-hour clock",
            "Bubble": "X: incidents, Y: average severity (1-4), size: open incidents",
            "Funnel": "Incidents at each stage of the workflow",
            "Gauge": "Share of resolved incidents within the target",
            "Sankey": "Flow from category to severity to current status",
        }
        with st.container(border=True):
            title("Plot gallery", "Pick a chart type to see the same data from a different angle", VIOLET)
            pick = st.selectbox("Plot", list(captions), key="gallery", label_visibility="collapsed")
            st.caption(captions[pick])
            needs_resolved = pick in ("Box plot", "Histogram", "Gauge")
            if df.empty or (needs_resolved and resolved.empty):
                st.info("Not enough data for these filters.")
            elif pick == "Donut":
                cnt = df["category"].value_counts()
                top = cnt.head(5)
                if cnt.iloc[5:].sum():
                    top["Other"] = cnt.iloc[5:].sum()
                fig = px.pie(names=top.index, values=top.values, hole=0.58, color_discrete_sequence=CAT)
                fig.update_traces(textinfo="percent", textfont_color="white", marker=dict(line=dict(color=CARD, width=3)))
                fig.update_layout(legend=dict(orientation="v", y=0.5, x=1.0))
                style(fig, 380, legend=True)
            elif pick == "Treemap":
                g = df.groupby(["location", "category"]).size().reset_index(name="count")
                fig = px.treemap(g, path=["location", "category"], values="count", color="count",
                                 color_continuous_scale=HEAT)
                fig.update_layout(coloraxis_showscale=False)
                fig.update_traces(marker=dict(line=dict(color=CARD, width=2)), textfont_color="white")
                style(fig, 420)
            elif pick == "Sunburst":
                fig = px.sunburst(df, path=["group", "category", "severity"], color="group", color_discrete_map=GROUP_COLORS)
                fig.update_traces(marker=dict(line=dict(color=CARD, width=2)), textfont_color="white")
                style(fig, 460)
            elif pick == "Stacked bars":
                cs = df.groupby(["category", "severity"]).size().reset_index(name="count")
                fig = px.bar(cs, x="count", y="category", color="severity", orientation="h",
                             color_discrete_map=SEV_COLORS, category_orders={"severity": SEVERITY_ORDER})
                style(fig, 380, legend=True, hbar=True)
            elif pick == "Area":
                d = df.groupby(["date", "group"]).size().reset_index(name="count")
                fig = px.area(d, x="date", y="count", color="group", color_discrete_map=GROUP_COLORS)
                style(fig, 340, legend=True)
            elif pick == "Box plot":
                fig = px.box(resolved, x="resolution_hrs", y="category", color="group", color_discrete_map=GROUP_COLORS)
                style(fig, 400, legend=True, hbar=True)
            elif pick == "Histogram":
                fig = px.histogram(resolved, x="resolution_hrs", nbins=30, color_discrete_sequence=[BLUE])
                fig.add_vline(x=sla, line_dash="dot", line_color=ORANGE, annotation_text=f"{sla} h target")
                style(fig, 340)
            elif pick == "Polar clock":
                hr = df.groupby("hour").size().reindex(range(24), fill_value=0)
                fig = px.bar_polar(r=hr.values, theta=[f"{h:02d}:00" for h in hr.index], color_discrete_sequence=[VIOLET])
                fig.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)",
                                             radialaxis=dict(gridcolor=GRID, color=MUTED),
                                             angularaxis=dict(gridcolor=GRID, color=MUTED, direction="clockwise", rotation=90)))
                style(fig, 420)
            elif pick == "Bubble":
                b = df.groupby("location").agg(incidents=("id", "count"), severity=("sev_score", "mean")).reset_index()
                b["open"] = b["location"].map(active["location"].value_counts()).fillna(0) + 1
                fig = px.scatter(b, x="incidents", y="severity", size="open", text="location", size_max=42,
                                 color_discrete_sequence=[TEAL])
                fig.update_traces(textposition="top center", marker=dict(opacity=.8, line=dict(color=CARD, width=2)))
                style(fig, 420)
            elif pick == "Funnel":
                counts = [int((df["status"] == st_).sum()) for st_ in STATUS_ORDER]
                fig = go.Figure(go.Funnel(y=STATUS_ORDER, x=counts, marker=dict(color=[BLUE, ORANGE, GREEN]),
                                          textfont=dict(color="white")))
                style(fig, 320)
            elif pick == "Gauge":
                fig = go.Figure(go.Indicator(mode="gauge+number", value=within, number=dict(suffix="%", font=dict(color=INK)),
                                             gauge=dict(axis=dict(range=[0, 100], tickcolor=MUTED), bar=dict(color=GREEN),
                                                        bgcolor=TRACK, borderwidth=0,
                                                        steps=[dict(range=[0, 60], color="#3A2326"),
                                                               dict(range=[60, 85], color="#3A3320"),
                                                               dict(range=[85, 100], color="#1F3A2A")])))
                style(fig, 320)
            elif pick == "Sankey":
                cats = list(df["category"].unique())
                nodes = cats + SEVERITY_ORDER + STATUS_ORDER
                idx = {n: i for i, n in enumerate(nodes)}
                l1 = df.groupby(["category", "severity"]).size().reset_index(name="n")
                l2 = df.groupby(["severity", "status"]).size().reset_index(name="n")
                src = [idx[x] for x in l1["category"]] + [idx[x] for x in l2["severity"]]
                dst = [idx[x] for x in l1["severity"]] + [idx[x] for x in l2["status"]]
                val = list(l1["n"]) + list(l2["n"])
                colors = [CAT[i % len(CAT)] for i in range(len(cats))] + [SEV_COLORS[x] for x in SEVERITY_ORDER] + [BLUE, ORANGE, GREEN]
                fig = go.Figure(go.Sankey(node=dict(label=nodes, color=colors, pad=14, thickness=14, line=dict(width=0)),
                                          link=dict(source=src, target=dst, value=val, color="rgba(147,161,181,.22)")))
                fig.update_layout(font=dict(color=INK, size=12))
                style(fig, 460)



def report_form():
    _, mid, _ = st.columns([1, 2, 1])
    with mid, st.container(border=True):
        title("Report an incident", "Anonymous. No name, email or ID is collected.", RED)
        if st.session_state.pop("flash", None):
            st.success(st.session_state.pop("flash_msg"))
        with st.form("report", clear_on_submit=True, border=False):
            c1, c2 = st.columns(2)
            category = c1.selectbox("Category", list(CATEGORIES))
            location = c2.selectbox("Location", list(LOCATIONS))
            severity = st.select_slider("How serious is it?", SEVERITY_ORDER, value="Medium")
            desc = st.text_area("What happened? (optional)", max_chars=300)
            if st.form_submit_button("Submit report", type="primary", use_container_width=True):
                rid = add_report(category, location, severity, desc)
                st.session_state["flash"] = True
                st.session_state["flash_msg"] = f"Thank you. Your report ID is {rid}. The dashboard has been updated."
                st.rerun()

tab_dash, tab_form = st.tabs(["📊 Dashboard", "📝 Report an incident"])
with tab_dash:
    st.fragment(run_every=interval if live else None)(dashboard)()
with tab_form:
    report_form()
