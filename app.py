"""
Dashboard d'analyse de KPI réseau mobile — Streamlit.
Données : data/network_kpi.csv (générées par generate_data.py).

Lancer en local :  streamlit run app.py
"""
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Network KPI Analytics", page_icon="📡", layout="wide")

# --- Seuils cibles (indicatifs) ---
THRESHOLDS = {
    "cssr": ("CSSR", 98.0, "min", "%"),          # ≥ 98 %
    "dcr": ("DCR", 2.0, "max", "%"),             # ≤ 2 %
    "availability": ("Disponibilité", 99.5, "min", "%"),
    "prb_util": ("PRB Utilisation", 80.0, "max", "%"),
    "hosr": ("HOSR", 97.0, "min", "%"),
}
PEAK_HOURS = list(range(19, 24))   # heures de pointe 19h–23h


@st.cache_data
def load_data():
    df = pd.read_csv("data/network_kpi.csv", parse_dates=["datetime"])
    df["date"] = pd.to_datetime(df["date"]).dt.date
    return df


def kpi_ok(col, value):
    """Retourne True si la valeur respecte le seuil cible."""
    if col not in THRESHOLDS:
        return None
    _, target, sense, _ = THRESHOLDS[col]
    return value >= target if sense == "min" else value <= target


df = load_data()

# ======================= SIDEBAR / FILTRES =======================
st.sidebar.title("📡 Network KPI")
st.sidebar.caption("Analyse de performance réseau mobile")

dates = sorted(df["date"].unique())
date_range = st.sidebar.select_slider(
    "Période", options=dates, value=(dates[0], dates[-1])
)
regions = st.sidebar.multiselect("Région", sorted(df["region"].unique()),
                                 default=sorted(df["region"].unique()))
technos = st.sidebar.multiselect("Technologie", ["2G", "3G", "4G", "5G"],
                                 default=["2G", "3G", "4G", "5G"])
peak_only = st.sidebar.checkbox("Heures de pointe uniquement (19h–23h)", value=False)

mask = (
    (df["date"] >= date_range[0]) & (df["date"] <= date_range[1])
    & (df["region"].isin(regions)) & (df["techno"].isin(technos))
)
if peak_only:
    mask &= df["hour"].isin(PEAK_HOURS)
fdf = df[mask]

st.sidebar.markdown("---")
st.sidebar.metric("Lignes analysées", f"{len(fdf):,}".replace(",", " "))
st.sidebar.metric("Cellules", fdf["cell_id"].nunique())
st.sidebar.caption("Données synthétiques réalistes · projet portfolio")

# ======================= EN-TÊTE =======================
st.title("📡 Network KPI Analytics")
st.markdown("Tableau de bord d'analyse de la **performance d'un réseau mobile** : "
            "tendances KPI, détection de cellules en **saturation**, **anomalies** et **pires cellules**.")

if fdf.empty:
    st.warning("Aucune donnée pour ces filtres.")
    st.stop()

# ======================= CARTES KPI =======================
st.subheader("Vue d'ensemble")
cols = st.columns(5)
summary = {
    "cssr": fdf["cssr"].mean(),
    "dcr": fdf["dcr"].mean(),
    "availability": fdf["availability"].mean(),
    "prb_util": fdf["prb_util"].mean(),
    "hosr": fdf["hosr"].mean(),
}
for col, (label, target, sense, unit) in THRESHOLDS.items():
    value = summary[col]
    ok = kpi_ok(col, value)
    icon = "✅" if ok else "⚠️"
    target_txt = f"{'≥' if sense == 'min' else '≤'} {target}{unit}"
    with cols[list(THRESHOLDS).index(col)]:
        st.metric(f"{icon} {label}", f"{value:.2f}{unit}", help=f"Cible : {target_txt}")

st.caption(f"Débit DL moyen : **{fdf['throughput_dl_mbps'].mean():.1f} Mbps** · "
           f"Utilisateurs (moyenne) : **{fdf['users'].mean():.0f}**")

# ======================= ONGLETS =======================
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["📈 Tendances", "🗺️ Carte", "🔴 Saturation", "🏆 Pires cellules", "🚨 Anomalies"]
)

# --- Tendances ---
with tab1:
    kpi_choice = st.selectbox(
        "KPI à visualiser",
        ["cssr", "dcr", "availability", "prb_util", "hosr", "throughput_dl_mbps"],
        format_func=lambda c: {"throughput_dl_mbps": "Débit DL (Mbps)"}.get(
            c, THRESHOLDS.get(c, (c,))[0]),
    )
    daily = fdf.groupby("date")[kpi_choice].mean().reset_index()
    fig = px.line(daily, x="date", y=kpi_choice, markers=True,
                  title=f"Évolution journalière — {kpi_choice}")
    if kpi_choice in THRESHOLDS:
        fig.add_hline(y=THRESHOLDS[kpi_choice][1], line_dash="dash",
                      line_color="red", annotation_text="seuil cible")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Profil horaire moyen** (charge PRB & utilisateurs)")
    hourly = fdf.groupby("hour")[["prb_util", "users"]].mean().reset_index()
    fig2 = px.bar(hourly, x="hour", y="prb_util",
                  title="PRB Utilisation moyenne par heure", labels={"prb_util": "PRB %"})
    fig2.add_hline(y=80, line_dash="dash", line_color="red")
    st.plotly_chart(fig2, use_container_width=True)

# --- Carte ---
with tab2:
    st.markdown("Chaque point = une cellule, **colorée par son PRB moyen** (rouge = saturée).")
    cell_agg = fdf.groupby(["cell_id", "region", "site", "techno"]).agg(
        lat=("lat", "first"), lon=("lon", "first"),
        prb=("prb_util", "mean"), dcr=("dcr", "mean"),
        availability=("availability", "mean"),
    ).reset_index()
    fig_map = px.scatter_mapbox(
        cell_agg, lat="lat", lon="lon", color="prb", size="dcr",
        hover_name="cell_id",
        hover_data={"region": True, "techno": True, "prb": ":.1f",
                    "dcr": ":.2f", "availability": ":.2f", "lat": False, "lon": False},
        color_continuous_scale="RdYlGn_r", range_color=(20, 100),
        zoom=6, height=560,
    )
    fig_map.update_layout(mapbox_style="open-street-map",
                          margin={"r": 0, "t": 0, "l": 0, "b": 0})
    st.plotly_chart(fig_map, use_container_width=True)

# --- Saturation ---
with tab3:
    st.markdown("Cellules **saturées** : PRB moyen aux heures de pointe **> 80 %**.")
    peak = fdf[fdf["hour"].isin(PEAK_HOURS)]
    sat = peak.groupby(["cell_id", "region", "techno"]).agg(
        prb_pic=("prb_util", "mean"),
        debit=("throughput_dl_mbps", "mean"),
        users=("users", "mean"),
    ).reset_index()
    sat = sat[sat["prb_pic"] > 80].sort_values("prb_pic", ascending=False)
    st.metric("Cellules saturées détectées", len(sat))
    if not sat.empty:
        sat_disp = sat.copy()
        sat_disp["prb_pic"] = sat_disp["prb_pic"].round(1)
        sat_disp["debit"] = sat_disp["debit"].round(1)
        sat_disp["users"] = sat_disp["users"].round(0)
        st.dataframe(sat_disp.rename(columns={
            "cell_id": "Cellule", "region": "Région", "techno": "Techno",
            "prb_pic": "PRB pic %", "debit": "Débit DL Mbps", "users": "Utilisateurs"}),
            use_container_width=True, hide_index=True)
        st.plotly_chart(px.bar(sat.head(15), x="cell_id", y="prb_pic", color="region",
                               title="Top 15 cellules saturées (PRB pic)"),
                        use_container_width=True)
    else:
        st.success("Aucune cellule saturée sur ce périmètre. 👍")

# --- Pires cellules ---
with tab4:
    metric = st.radio("Trier par", ["DCR (taux de coupure)", "Disponibilité"],
                      horizontal=True)
    agg = fdf.groupby(["cell_id", "region", "techno"]).agg(
        dcr=("dcr", "mean"), availability=("availability", "mean"),
        cssr=("cssr", "mean")).reset_index()
    if metric.startswith("DCR"):
        worst = agg.sort_values("dcr", ascending=False).head(15)
    else:
        worst = agg.sort_values("availability", ascending=True).head(15)
    for c in ["dcr", "availability", "cssr"]:
        worst[c] = worst[c].round(2)
    st.dataframe(worst.rename(columns={
        "cell_id": "Cellule", "region": "Région", "techno": "Techno",
        "dcr": "DCR %", "availability": "Dispo %", "cssr": "CSSR %"}),
        use_container_width=True, hide_index=True)

# --- Anomalies ---
with tab5:
    st.markdown("Lignes signalées : **CSSR < 95** · **DCR > 2** · **Dispo < 99** · **PRB > 90**.")
    anomalies = fdf[(fdf["cssr"] < 95) | (fdf["dcr"] > 2) |
                    (fdf["availability"] < 99) | (fdf["prb_util"] > 90)]
    c1, c2 = st.columns(2)
    c1.metric("Lignes en anomalie", f"{len(anomalies):,}".replace(",", " "))
    c2.metric("Part du trafic", f"{len(anomalies) / len(fdf) * 100:.1f} %")
    by_region = anomalies.groupby("region").size().reset_index(name="anomalies")
    if not by_region.empty:
        st.plotly_chart(px.bar(by_region, x="region", y="anomalies",
                               title="Anomalies par région", color="region"),
                        use_container_width=True)
    st.dataframe(
        anomalies.sort_values("dcr", ascending=False).head(50)[
            ["datetime", "region", "cell_id", "techno", "cssr", "dcr",
             "availability", "prb_util"]],
        use_container_width=True, hide_index=True)

st.markdown("---")
st.caption("Projet portfolio — Cheikh Sall · données synthétiques · "
           "[Portfolio](https://kheuch1492.github.io/) · "
           "[Guide télécom](https://kheuch1492.github.io/reseau-telecom/)")
