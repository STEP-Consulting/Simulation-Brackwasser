
import os
import hmac
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

import simulation as sim


# ============================================================
# SEITENKONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Brackwasser-Aufbereitung | Simulation",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# DESIGN / CSS
# ============================================================

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        background: #f4f7fb;
    }

    [data-testid="stHeader"] {
        background: rgba(244,247,251,0.9);
    }

    [data-testid="stSidebar"] {
        background: #101d32;
        border-right: 1px solid #263750;
    }

    [data-testid="stSidebar"] * {
        color: #e8eef8;
    }

    [data-testid="stSidebar"] label {
        color: #d3deed !important;
    }

    [data-testid="stSidebar"] input,
    [data-testid="stSidebar"] textarea {
        color: #101d32 !important;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background: #1b2b44;
        border-color: #3a4d68;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] * {
        color: #ffffff !important;
    }

    [data-testid="stSidebar"] hr {
        border-color: #34445c;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    .hero {
        background: linear-gradient(115deg, #10213b 0%, #173c60 65%, #176b78 100%);
        border-radius: 22px;
        padding: 30px 34px;
        color: white;
        margin-bottom: 24px;
        box-shadow: 0 12px 30px rgba(16, 33, 59, 0.13);
    }

    .hero-kicker {
        color: #9edbdc;
        font-size: 0.76rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.13em;
        margin-bottom: 8px;
    }

    .hero h1 {
        color: white;
        font-size: 2rem;
        font-weight: 800;
        margin: 0 0 8px 0;
        letter-spacing: -0.04em;
    }

    .hero p {
        color: #d2e0ed;
        margin: 0;
        font-size: 0.98rem;
    }

    .section-heading {
        color: #152840;
        font-weight: 800;
        font-size: 1.25rem;
        margin: 10px 0 4px 0;
        letter-spacing: -0.025em;
    }

    .section-subtitle {
        color: #718096;
        font-size: 0.88rem;
        margin-bottom: 16px;
    }

    .kpi-card {
        background: white;
        border: 1px solid #e4eaf2;
        border-radius: 16px;
        padding: 17px 19px;
        min-height: 118px;
        box-shadow: 0 3px 12px rgba(20, 42, 70, 0.035);
    }

    .kpi-label {
        color: #718096;
        font-size: 0.76rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.055em;
        margin-bottom: 9px;
    }

    .kpi-value {
        color: #152840;
        font-size: 1.7rem;
        font-weight: 800;
        letter-spacing: -0.045em;
        line-height: 1.15;
    }

    .kpi-unit {
        color: #7b8ba0;
        font-size: 0.78rem;
        margin-top: 5px;
    }

    .panel {
        background: white;
        border: 1px solid #e4eaf2;
        border-radius: 16px;
        padding: 20px 22px;
        box-shadow: 0 3px 12px rgba(20, 42, 70, 0.035);
        margin-bottom: 16px;
    }

    .process-wrap {
        background: white;
        border: 1px solid #e4eaf2;
        border-radius: 16px;
        padding: 20px;
        margin: 14px 0 22px 0;
    }

    .process-row {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        flex-wrap: wrap;
    }

    .process-node {
        background: #edf4fa;
        border: 1px solid #d6e4f0;
        color: #193b5b;
        border-radius: 12px;
        padding: 13px 17px;
        text-align: center;
        min-width: 112px;
        font-size: 0.83rem;
        font-weight: 700;
    }

    .process-node.active {
        background: #e0f4f1;
        border-color: #8dd1c5;
        color: #12675e;
    }

    .process-node small {
        display: block;
        color: #718096;
        font-weight: 500;
        font-size: 0.7rem;
        margin-top: 3px;
    }

    .process-arrow {
        color: #9aabba;
        font-size: 1.25rem;
        font-weight: 700;
    }

    .status-ok {
        display: inline-block;
        padding: 5px 10px;
        border-radius: 20px;
        color: #13745e;
        background: #e4f5ef;
        font-size: 0.78rem;
        font-weight: 700;
    }

    .status-warning {
        display: inline-block;
        padding: 5px 10px;
        border-radius: 20px;
        color: #986516;
        background: #fff3d8;
        font-size: 0.78rem;
        font-weight: 700;
    }

    .sidebar-title {
        font-size: 0.76rem;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        color: #8fa6c1;
        font-weight: 800;
        margin: 4px 0 12px 0;
    }

    div[data-testid="stMetric"] {
        background: white;
        border: 1px solid #e4eaf2;
        padding: 15px 18px;
        border-radius: 14px;
    }

    div[data-testid="stMetricLabel"] {
        color: #718096;
    }

    div[data-testid="stMetricValue"] {
        color: #152840;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: transparent;
    }

    .stTabs [data-baseweb="tab"] {
        background: #e9eff6;
        border-radius: 10px 10px 0 0;
        padding: 10px 17px;
        color: #50647b;
        font-weight: 700;
    }

    .stTabs [aria-selected="true"] {
        background: white !important;
        color: #173c60 !important;
    }

    div.stButton > button {
        border-radius: 10px;
        font-weight: 700;
    }

    .footer-note {
        color: #91a0b2;
        font-size: 0.75rem;
        text-align: center;
        margin-top: 30px;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# PASSWORTSCHUTZ
# ============================================================

def passwort_pruefen():
    try:
        passwort = st.secrets.get("password", "")
    except Exception:
        passwort = ""

    if not passwort:
        passwort = os.getenv("APP_PASSWORD", "")

    if not passwort:
        return True

    if st.session_state.get("auth_ok", False):
        return True

    st.markdown("""
    <div class="hero">
        <div class="hero-kicker">Simulation Environment</div>
        <h1>Brackwasser-Aufbereitung</h1>
        <p>Bitte melde dich an, um die Simulation zu öffnen.</p>
    </div>
    """, unsafe_allow_html=True)

    eingabe = st.text_input("Passwort", type="password")

    if st.button("Anmelden", type="primary"):
        if hmac.compare_digest(str(eingabe), str(passwort)):
            st.session_state["auth_ok"] = True
            st.rerun()
        else:
            st.error("Das Passwort ist nicht korrekt.")

    return False


if not passwort_pruefen():
    st.stop()


# ============================================================
# HILFSFUNKTIONEN
# ============================================================

def zahl(value, digits=2, fallback="–"):
    """Formatiert Zahlen robust."""
    try:
        if value is None or pd.isna(value):
            return fallback
        return f"{float(value):,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return fallback


def kpi_card(label, value, unit=""):
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-unit">{unit}</div>
    </div>
    """, unsafe_allow_html=True)


def section_title(title, subtitle=None):
    st.markdown(f'<div class="section-heading">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(
            f'<div class="section-subtitle">{subtitle}</div>',
            unsafe_allow_html=True
        )


def get_value(dictionary, key, default=None):
    try:
        return dictionary.get(key, default)
    except Exception:
        return default


def to_float(value, default=0.0):
    try:
        return float(value)
    except Exception:
        return default


def active_stages(variant):
    """Ermittelt aktive Verfahrensstufen aus der gewählten Variante."""
    try:
        p = sim.mit_variante(sim.standard_parameter(), variant)
        nf_active = bool(p.get("nf", False))
        fcdi_active = bool(p.get("fcdi", False))
        return nf_active, fcdi_active
    except Exception:
        name = str(variant).lower()
        return ("nf" in name, "fcdi" in name)


def process_diagram(nf_active, fcdi_active):
    nf_class = "active" if nf_active else ""
    fcdi_class = "active" if fcdi_active else ""

    nf_text = "aktiv" if nf_active else "nicht aktiv"
    fcdi_text = "aktiv" if fcdi_active else "nicht aktiv"

    st.markdown(f"""
    <div class="process-wrap">
        <div class="process-row">
            <div class="process-node active">
                Rohwasser
                <small>Zulauf</small>
            </div>
            <div class="process-arrow">→</div>
            <div class="process-node active">
                Umkehrosmose
                <small>UO</small>
            </div>
            <div class="process-arrow">→</div>
            <div class="process-node {nf_class}">
                Nanofiltration
                <small>{nf_text}</small>
            </div>
            <div class="process-arrow">→</div>
            <div class="process-node {fcdi_class}">
                FCDI
                <small>{fcdi_text}</small>
            </div>
            <div class="process-arrow">→</div>
            <div class="process-node active">
                Produktwasser
                <small>Endprodukt</small>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def make_bar_chart(df, x, y, title, y_title=None):
    fig = px.bar(
        df,
        x=x,
        y=y,
        title=title,
        text_auto=".2f",
    )
    fig.update_layout(
        template="plotly_white",
        title_font_size=16,
        title_font_color="#19324d",
        font=dict(family="DM Sans", color="#52657a"),
        margin=dict(l=15, r=15, t=55, b=15),
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_title=None,
        yaxis_title=y_title,
    )
    return fig


# ============================================================
# SIDEBAR: SIMULATIONSPARAMETER
# ============================================================

p_default = sim.standard_parameter()

st.sidebar.markdown("""
<div style="padding: 10px 0 20px 0;">
    <div style="font-size:0.72rem; color:#8fa6c1; font-weight:800;
                letter-spacing:0.14em; text-transform:uppercase;">
        Simulation Control
    </div>
    <div style="font-size:1.35rem; color:white; font-weight:800;
                margin-top:5px;">
        Prozessparameter
    </div>
    <div style="font-size:0.78rem; color:#aabbd0; margin-top:4px;">
        Modell konfigurieren
    </div>
</div>
""", unsafe_allow_html=True)


# --- Verfahrensvariante ---

st.sidebar.markdown('<div class="sidebar-title">01 · Verfahren</div>', unsafe_allow_html=True)

varianten = list(sim.VARIANTEN)
variante = st.sidebar.selectbox(
    "Verfahrenskonfiguration",
    varianten,
    index=0,
)

nf_active, fcdi_active = active_stages(variante)


# --- Rohwasser ---

st.sidebar.markdown("---")
st.sidebar.markdown('<div class="sidebar-title">02 · Rohwasser</div>', unsafe_allow_html=True)

v_feed = st.sidebar.number_input(
    "Rohwasserstrom [m³/h]",
    min_value=0.01,
    value=to_float(p_default.get("v_feed", 100.0), 100.0),
    step=5.0,
)

tds_feed = st.sidebar.number_input(
    "TDS Rohwasser [mg/L]",
    min_value=0.0,
    value=to_float(p_default.get("tds_feed", 5000.0), 5000.0),
    step=100.0,
)

so4_feed = st.sidebar.number_input(
    "Sulfat Rohwasser [mg/L]",
    min_value=0.0,
    value=to_float(p_default.get("so4_feed", 1000.0), 1000.0),
    step=50.0,
)


# --- Umkehrosmose ---

st.sidebar.markdown("---")
st.sidebar.markdown('<div class="sidebar-title">03 · Umkehrosmose</div>', unsafe_allow_html=True)

y_uo = st.sidebar.slider(
    "UO-Ausbeute",
    min_value=0.05,
    max_value=0.95,
    value=to_float(p_default.get("y_uo", 0.45), 0.45),
    step=0.01,
    format="%.2f",
)


# --- Nanofiltration ---

st.sidebar.markdown("---")
st.sidebar.markdown('<div class="sidebar-title">04 · Nanofiltration</div>', unsafe_allow_html=True)

druck_interpolation_default = bool(p_default.get("druck_interpolation", False))

druck_interpolation = st.sidebar.checkbox(
    "Druckabhängige Ausbeute verwenden",
    value=druck_interpolation_default,
    disabled=not nf_active,
)

p_nf = st.sidebar.number_input(
    "NF-Druck [bar]",
    min_value=0.0,
    value=to_float(p_default.get("p_nf", 10.0), 10.0),
    step=0.5,
    disabled=not nf_active,
)

y_nf = st.sidebar.slider(
    "NF-Ausbeute",
    min_value=0.05,
    max_value=0.95,
    value=to_float(p_default.get("y_nf", 0.5), 0.5),
    step=0.01,
    format="%.2f",
    disabled=(not nf_active) or druck_interpolation,
)

nf_perm_produkt_anteil = st.sidebar.slider(
    "NF-Permeat im Produkt",
    min_value=0.0,
    max_value=1.0,
    value=to_float(p_default.get("nf_perm_produkt_anteil", 1.0), 1.0),
    step=0.05,
    disabled=not nf_active,
)

nf_modul = st.sidebar.selectbox(
    "NF-Modul",
    options=["A", "B"],
    index=0 if p_default.get("nf_modul", "A") == "A" else 1,
    disabled=not nf_active,
)

nf_energie_basis = st.sidebar.selectbox(
    "NF-Energiebasis",
    options=["zulauf", "permeat"],
    index=0 if p_default.get("nf_energie_basis", "zulauf") == "zulauf" else 1,
    disabled=not nf_active,
)


# --- FCDI ---

st.sidebar.markdown("---")
st.sidebar.markdown('<div class="sidebar-title">05 · FCDI</div>', unsafe_allow_html=True)

y_fcdi = st.sidebar.slider(
    "FCDI-Ausbeute",
    min_value=0.05,
    max_value=0.95,
    value=to_float(p_default.get("y_fcdi", 0.5), 0.5),
    step=0.01,
    format="%.2f",
    disabled=not fcdi_active,
)


# --- Energie und Wirtschaftlichkeit ---

st.sidebar.markdown("---")
st.sidebar.markdown('<div class="sidebar-title">06 · Energie & Kosten</div>', unsafe_allow_html=True)

eta_pumpe = st.sidebar.slider(
    "Pumpenwirkungsgrad",
    min_value=0.30,
    max_value=0.95,
    value=to_float(p_default.get("eta_pumpe", 0.75), 0.75),
    step=0.01,
    format="%.2f",
)

strompreis = st.sidebar.number_input(
    "Strompreis [€/kWh]",
    min_value=0.0,
    value=to_float(p_default.get("strompreis", 0.20), 0.20),
    step=0.01,
    format="%.3f",
)


# --- Modelloptionen ---

st.sidebar.markdown("---")
st.sidebar.markdown('<div class="sidebar-title">07 · Modelloptionen</div>', unsafe_allow_html=True)

bilanz_modus = st.sidebar.selectbox(
    "Bilanzmodus",
    options=["korrekt", "excel"],
    index=0 if p_default.get("bilanz_modus", "korrekt") == "korrekt" else 1,
)

range_modus = st.sidebar.selectbox(
    "Kennlinien außerhalb des Bereichs",
    options=["streng", "extrapolieren"],
    index=0 if p_default.get("range_modus", "streng") == "streng" else 1,
)


# ============================================================
# PARAMETER ZUSAMMENFÜHREN UND SIMULATION
# ============================================================

p_basis = dict(p_default)

p_basis.update({
    "v_feed": v_feed,
    "tds_feed": tds_feed,
    "so4_feed": so4_feed,
    "y_uo": y_uo,
    "druck_interpolation": druck_interpolation,
    "p_nf": p_nf,
    "y_nf": y_nf,
    "nf_perm_produkt_anteil": nf_perm_produkt_anteil,
    "nf_modul": nf_modul,
    "nf_energie_basis": nf_energie_basis,
    "y_fcdi": y_fcdi,
    "eta_pumpe": eta_pumpe,
    "strompreis": strompreis,
    "bilanz_modus": bilanz_modus,
    "range_modus": range_modus,
})

p_einzel = sim.mit_variante(p_basis, variante)


# ============================================================
# HAUPTBEREICH: HEADER
# ============================================================

st.markdown("""
<div class="hero">
    <div class="hero-kicker">Water Treatment · Process Simulation</div>
    <h1>Brackwasser-Aufbereitung</h1>
    <p>
        Simulation, Analyse und Vergleich von Umkehrosmose,
        Nanofiltration und kapazitiver Entionisierung.
    </p>
</div>
""", unsafe_allow_html=True)


# ============================================================
# SIMULATION AUSFÜHREN
# ============================================================

try:
    res = sim.simuliere(p_einzel)
    kenn = res["kenn"]
    df = res["df"]
    warnungen = res.get("warnungen", [])
    simulation_ok = True

except Exception as e:
    simulation_ok = False
    st.error(f"Die Simulation konnte nicht ausgeführt werden: {e}")
    st.stop()


# ============================================================
# STATUS UND PROZESSÜBERSICHT
# ============================================================

col_status, col_variant = st.columns([1, 2])

with col_status:
    if kenn.get("gueltig", True):
        st.markdown('<span class="status-ok">● Simulation berechnet</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="status-warning">● Ergebnis prüfen</span>', unsafe_allow_html=True)

with col_variant:
    st.markdown(
        f"<div style='text-align:right;color:#718096;font-size:0.85rem;'>"
        f"Aktive Konfiguration: <b style='color:#193b5b'>{variante}</b></div>",
        unsafe_allow_html=True,
    )

process_diagram(nf_active, fcdi_active)


# ============================================================
# KPI DASHBOARD
# ============================================================

section_title(
    "Auf einen Blick",
    "Die wichtigsten Leistungskennzahlen der aktuellen Verfahrenskonfiguration."
)

v_produkt = kenn.get("v_produkt")
tds_produkt = kenn.get("tds_produkt")
ausbeute = kenn.get("ausbeute")
e_gesamt = get_value(kenn.get("e_spez", {}), "gesamt")
v_sole = kenn.get("v_sole")
energiekosten = kenn.get("energiekosten_ct_m3")

kpi_cols = st.columns(4)

with kpi_cols[0]:
    kpi_card(
        "Produktwasser",
        zahl(v_produkt, 1),
        "m³/h",
    )

with kpi_cols[1]:
    kpi_card(
        "Produktqualität",
        zahl(tds_produkt, 0),
        "mg/L TDS",
    )

with kpi_cols[2]:
    kpi_card(
        "Gesamtausbeute",
        zahl(ausbeute * 100 if ausbeute is not None else None, 1),
        "%",
    )

with kpi_cols[3]:
    kpi_card(
        "Spezifischer Energiebedarf",
        zahl(e_gesamt, 2),
        "kWh/m³ Produkt",
    )

kpi_cols_2 = st.columns(3)

with kpi_cols_2[0]:
    kpi_card(
        "Konzentratstrom",
        zahl(v_sole, 1),
        "m³/h",
    )

with kpi_cols_2[1]:
    kpi_card(
        "Energiekosten",
        zahl(energiekosten, 2),
        "ct/m³ Produkt",
    )

with kpi_cols_2[2]:
    kpi_card(
        "Sulfat im Produkt",
        zahl(kenn.get("so4_produkt"), 1),
        "mg/L",
    )


# ============================================================
# WARNUNGEN
# ============================================================

if warnungen:
    with st.expander(f"Modellhinweise und Warnungen ({len(warnungen)})", expanded=False):
        for warnung in warnungen:
            st.warning(str(warnung))


# ============================================================
# NAVIGATION
# ============================================================

st.markdown("<br>", unsafe_allow_html=True)

tab_dashboard, tab_bilanz, tab_energie, tab_vergleich, tab_studie = st.tabs([
    "Dashboard",
    "Stoffstrombilanz",
    "Energie & Kosten",
    "Variantenvergleich",
    "Parameterstudie",
])


# ============================================================
# TAB 1: DASHBOARD
# ============================================================

with tab_dashboard:

    section_title(
        "Prozessleistung",
        "Verteilung der Volumenströme und Wasserqualität entlang des Prozesses."
    )

    col_flow, col_quality = st.columns(2)

    with col_flow:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("**Volumenstrom je Prozessstufe**")

        if isinstance(df, pd.DataFrame) and not df.empty:
            if "Strom" in df.columns and "Volumenstrom (m³/h)" in df.columns:
                fig = px.bar(
                    df,
                    x="Strom",
                    y="Volumenstrom (m³/h)",
                    text_auto=".1f",
                )
                fig.update_layout(
                    template="plotly_white",
                    showlegend=False,
                    margin=dict(l=10, r=10, t=20, b=10),
                    xaxis_title=None,
                    yaxis_title="Volumenstrom [m³/h]",
                    font=dict(family="DM Sans", color="#52657a"),
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Die erwarteten Volumenstrom-Spalten sind nicht vorhanden.")
        else:
            st.info("Keine Stromdaten verfügbar.")

        st.markdown('</div>', unsafe_allow_html=True)

    with col_quality:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("**Salzkonzentration je Prozessstufe**")

        if isinstance(df, pd.DataFrame) and not df.empty:
            if "Strom" in df.columns and "TDS (mg/L)" in df.columns:
                fig = px.bar(
                    df,
                    x="Strom",
                    y="TDS (mg/L)",
                    text_auto=".0f",
                )
                fig.update_layout(
                    template="plotly_white",
                    showlegend=False,
                    margin=dict(l=10, r=10, t=20, b=10),
                    xaxis_title=None,
                    yaxis_title="TDS [mg/L]",
                    font=dict(family="DM Sans", color="#52657a"),
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Die erwarteten TDS-Spalten sind nicht vorhanden.")
        else:
            st.info("Keine Konzentrationsdaten verfügbar.")

        st.markdown('</div>', unsafe_allow_html=True)

    section_title("Ergebnisbewertung")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("**Wasserqualität**")
        st.metric(
            "TDS im Produkt",
            f"{zahl(tds_produkt, 0)} mg/L",
        )
        st.metric(
            "Sulfat im Produkt",
            f"{zahl(kenn.get('so4_produkt'), 1)} mg/L",
        )
        st.markdown('</div>', unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("**Rückhalt**")
        st.metric(
            "Gesamtrückhalt",
            f"{zahl(kenn.get('rueckhalt_gesamt', 0) * 100, 1)} %",
        )
        st.metric(
            "Sulfatrückhalt",
            f"{zahl(kenn.get('rueckhalt_so4_gesamt', 0) * 100, 1)} %",
        )
        st.markdown('</div>', unsafe_allow_html=True)

    with c3:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("**Konzentrat**")
        st.metric(
            "TDS in der Sole",
            f"{zahl(kenn.get('tds_sole'), 0)} mg/L",
        )
        st.metric(
            "Sulfat in der Sole",
            f"{zahl(kenn.get('so4_sole'), 0)} mg/L",
        )
        st.markdown('</div>', unsafe_allow_html=True)


# ============================================================
# TAB 2: STOFFSTROMBILANZ
# ============================================================

with tab_bilanz:

    section_title(
        "Stoffstrombilanz",
        "Volumenströme, Salzfrachten und Konzentrationen der einzelnen Prozessströme."
    )

    if isinstance(df, pd.DataFrame) and not df.empty:

        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("**Stromdaten**")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
        )

        csv = df.to_csv(index=False).encode("utf-8-sig")

        st.download_button(
            "Stoffstrombilanz als CSV herunterladen",
            data=csv,
            file_name="stoffstrombilanz.csv",
            mime="text/csv",
        )

        st.markdown('</div>', unsafe_allow_html=True)

        if "Strom" in df.columns and "TDS-Fracht (g/h)" in df.columns:
            section_title("Salzfracht")

            fig = px.bar(
                df,
                x="Strom",
                y="TDS-Fracht (g/h)",
                text_auto=".1f",
            )
            fig.update_layout(
                template="plotly_white",
                margin=dict(l=10, r=10, t=20, b=10),
                xaxis_title=None,
                yaxis_title="TDS-Fracht [g/h]",
                font=dict(family="DM Sans", color="#52657a"),
            )
            st.plotly_chart(fig, use_container_width=True)

        # Bilanzabweichungen
        st.markdown("### Bilanzkontrolle")

        b1, b2 = st.columns(2)

        with b1:
            st.metric(
                "Wasserbilanzabweichung",
                f"{zahl(kenn.get('wasserbilanz_abw'), 4)}",
            )

        with b2:
            st.metric(
                "Salzbilanzabweichung",
                f"{zahl(kenn.get('salzbilanz_abw'), 4)}",
            )

    else:
        st.info("Für diese Simulation liegen keine Stoffstromdaten vor.")


# ============================================================
# TAB 3: ENERGIE UND WIRTSCHAFTLICHKEIT
# ============================================================

with tab_energie:

    section_title(
        "Energiebedarf",
        "Spezifischer Energiebedarf und Leistungsaufnahme der einzelnen Verfahrensstufen."
    )

    e_spez = kenn.get("e_spez", {})

    e_uo = get_value(e_spez, "uo")
    e_nf = get_value(e_spez, "nf")
    e_fcdi = get_value(e_spez, "fcdi")
    e_total = get_value(e_spez, "gesamt")

    energy_data = pd.DataFrame({
        "Verfahrensstufe": ["UO", "NF", "FCDI"],
        "Energiebedarf": [
            to_float(e_uo),
            to_float(e_nf),
            to_float(e_fcdi),
        ],
    })

    energy_data = energy_data[energy_data["Energiebedarf"] >= 0]

    st.markdown('<div class="panel">', unsafe_allow_html=True)

    fig = px.bar(
        energy_data,
        x="Verfahrensstufe",
        y="Energiebedarf",
        text_auto=".2f",
    )

    fig.update_layout(
        template="plotly_white",
        showlegend=False,
        margin=dict(l=10, r=10, t=20, b=10),
        xaxis_title=None,
        yaxis_title="Spezifischer Energiebedarf [kWh/m³]",
        font=dict(family="DM Sans", color="#52657a"),
    )

    st.plotly_chart(fig, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    section_title("Elektrische Leistung")

    power_cols = st.columns(4)

    with power_cols[0]:
        kpi_card("UO-Leistung", zahl(kenn.get("p_uo_kw"), 2), "kW")

    with power_cols[1]:
        kpi_card("NF-Leistung", zahl(kenn.get("p_nf_kw"), 2), "kW")

    with power_cols[2]:
        kpi_card("FCDI-Leistung", zahl(kenn.get("p_fcdi_kw"), 2), "kW")

    with power_cols[3]:
        kpi_card("Gesamtleistung", zahl(kenn.get("leistung_kw"), 2), "kW")

    st.markdown("<br>", unsafe_allow_html=True)

    section_title(
        "Wirtschaftlichkeit",
        "Abschätzung der Stromkosten auf Basis des eingestellten Strompreises."
    )

    cost_cols = st.columns(3)

    with cost_cols[0]:
        kpi_card("Strompreis", zahl(strompreis, 3), "€/kWh")

    with cost_cols[1]:
        kpi_card(
            "Spezifische Energiekosten",
            zahl(energiekosten, 2),
            "ct/m³ Produkt",
        )

    with cost_cols[2]:
        kosten_euro = None
        try:
            kosten_euro = (
                float(kenn.get("leistung_kw"))
                * float(strompreis)
            )
        except Exception:
            pass

        kpi_card(
            "Laufende Stromkosten",
            zahl(kosten_euro, 2),
            "€/h",
        )

    with st.expander("Berechnungsgrundlagen"):
        st.write({
            "Strompreis [€/kWh]": strompreis,
            "Pumpenwirkungsgrad": eta_pumpe,
            "Spezifischer Energiebedarf [kWh/m³]": e_total,
            "Gesamtleistung [kW]": kenn.get("leistung_kw"),
            "Energiekosten [ct/m³]": energiekosten,
        })


# ============================================================
# TAB 4: VARIANTENVERGLEICH
# ============================================================

with tab_vergleich:

    section_title(
        "Variantenvergleich",
        "Vergleich der verfügbaren Prozesskonfigurationen unter identischen Zulaufbedingungen."
    )

    try:
        vergleich = sim.vergleich(p_basis)

        if isinstance(vergleich, pd.DataFrame):
            vergleich_df = vergleich.copy()

        elif isinstance(vergleich, dict):
            vergleich_df = pd.DataFrame(vergleich)

        else:
            vergleich_df = pd.DataFrame(vergleich)

        if vergleich_df.empty:
            st.info("Der Variantenvergleich hat keine Daten zurückgegeben.")

        else:
            st.markdown('<div class="panel">', unsafe_allow_html=True)

            st.markdown("**Vergleichstabelle**")

            st.dataframe(
                vergleich_df,
                use_container_width=True,
                hide_index=True,
            )

            st.markdown('</div>', unsafe_allow_html=True)

            # Mögliche Spaltennamen erkennen
            variant_col = next(
                (
                    c for c in vergleich_df.columns
                    if str(c).lower() in ["variante", "verfahren", "konfiguration", "name"]
                ),
                None,
            )

            if variant_col is None:
                variant_col = vergleich_df.columns[0]

            numeric_cols = vergleich_df.select_dtypes(include=np.number).columns.tolist()

            if numeric_cols:
                metric_options = numeric_cols

                default_metric = next(
                    (
                        c for c in metric_options
                        if any(term in str(c).lower() for term in ["ausbeute", "e_gesamt", "tds_produkt"])
                    ),
                    metric_options[0],
                )

                selected_metric = st.selectbox(
                    "Kennzahl für den grafischen Vergleich",
                    metric_options,
                    index=metric_options.index(default_metric),
                    key="vergleich_metric",
                )

                fig = px.bar(
                    vergleich_df,
                    x=variant_col,
                    y=selected_metric,
                    color=variant_col,
                    text_auto=".2f",
                )

                fig.update_layout(
                    template="plotly_white",
                    showlegend=False,
                    margin=dict(l=10, r=10, t=20, b=10),
                    xaxis_title=None,
                    yaxis_title=selected_metric,
                    font=dict(family="DM Sans", color="#52657a"),
                )

                st.plotly_chart(fig, use_container_width=True)

            csv = vergleich_df.to_csv(index=False).encode("utf-8-sig")

            st.download_button(
                "Variantenvergleich als CSV herunterladen",
                data=csv,
                file_name="variantenvergleich.csv",
                mime="text/csv",
            )

    except Exception as e:
        st.warning(
            "Der Variantenvergleich konnte nicht dargestellt werden. "
            f"Details: {e}"
        )


# ============================================================
# TAB 5: PARAMETERSTUDIE
# ============================================================

with tab_studie:

    section_title(
        "Parameterstudie",
        "Untersuche, wie sich einzelne Betriebsparameter auf die Prozessleistung auswirken."
    )

    st.markdown('<div class="panel">', unsafe_allow_html=True)

    parameter_options = {
        "UO-Ausbeute": "y_uo",
        "NF-Ausbeute": "y_nf",
        "FCDI-Ausbeute": "y_fcdi",
        "NF-Druck": "p_nf",
        "Strompreis": "strompreis",
        "Pumpenwirkungsgrad": "eta_pumpe",
        "Rohwasserstrom": "v_feed",
        "TDS im Rohwasser": "tds_feed",
    }

    parameter_labels = []

    for label, key in parameter_options.items():
        if key == "y_nf" and not nf_active:
            continue
        if key == "p_nf" and not nf_active:
            continue
        if key == "y_fcdi" and not fcdi_active:
            continue
        parameter_labels.append(label)

    selected_parameter_label = st.selectbox(
        "Zu untersuchender Parameter",
        parameter_labels,
        key="studie_parameter",
    )

    selected_parameter = parameter_options[selected_parameter_label]

    parameter_current = to_float(
        p_basis.get(selected_parameter, 0.5),
        0.5,
    )

    if selected_parameter in ["y_uo", "y_nf", "y_fcdi", "eta_pumpe"]:
        minimum = 0.05 if selected_parameter != "eta_pumpe" else 0.30
        maximum = 0.95
        step = 0.01

    elif selected_parameter == "p_nf":
        minimum = 0.0
        maximum = max(parameter_current * 2.0, 20.0)
        step = 0.5

    elif selected_parameter == "strompreis":
        minimum = 0.0
        maximum = max(parameter_current * 3.0, 1.0)
        step = 0.01

    elif selected_parameter == "v_feed":
        minimum = max(0.01, parameter_current * 0.2)
        maximum = max(parameter_current * 2.0, 10.0)
        step = 1.0

    else:
        minimum = 0.0
        maximum = max(parameter_current * 2.0, 1000.0)
        step = 50.0

    default_min = max(minimum, parameter_current * 0.5)
    default_max = min(maximum, parameter_current * 1.5)

    if default_min >= default_max:
        default_min = minimum
        default_max = maximum

    col_min, col_max, col_steps = st.columns(3)

    with col_min:
        study_min = st.number_input(
            "Minimalwert",
            min_value=float(minimum),
            max_value=float(maximum),
            value=float(default_min),
            step=float(step),
            key=f"study_min_{selected_parameter}",
        )

    with col_max:
        study_max = st.number_input(
            "Maximalwert",
            min_value=float(minimum),
            max_value=float(maximum),
            value=float(default_max),
            step=float(step),
            key=f"study_max_{selected_parameter}",
        )

    with col_steps:
        study_steps = st.number_input(
            "Anzahl Stützstellen",
            min_value=3,
            max_value=31,
            value=9,
            step=2,
            key="study_steps",
        )

    st.markdown('</div>', unsafe_allow_html=True)

    if study_min >= study_max:
        st.error("Der Maximalwert muss größer als der Minimalwert sein.")

    elif st.button("Parameterstudie berechnen", type="primary"):

        werte = np.linspace(
            float(study_min),
            float(study_max),
            int(study_steps),
        )

        try:
            studie_df = sim.parameterstudie(
                p_einzel,
                selected_parameter,
                werte,
            )

            if not isinstance(studie_df, pd.DataFrame):
                studie_df = pd.DataFrame(studie_df)

            st.session_state["parameterstudie_df"] = studie_df
            st.session_state["parameterstudie_key"] = selected_parameter
            st.session_state["parameterstudie_label"] = selected_parameter_label

        except Exception as e:
            st.error(f"Die Parameterstudie konnte nicht berechnet werden: {e}")

    if "parameterstudie_df" in st.session_state:

        studie_df = st.session_state["parameterstudie_df"]

        if not studie_df.empty:

            st.markdown("<br>", unsafe_allow_html=True)

            section_title(
                "Ergebnisse der Parameterstudie",
                f"Variation von: {st.session_state.get('parameterstudie_label', '')}"
            )

            possible_metrics = [
                "ausbeute",
                "tds_produkt",
                "e_gesamt",
                "v_sole",
                "tds_sole",
                "v_produkt",
            ]

            available_metrics = [
                c for c in possible_metrics
                if c in studie_df.columns
            ]

            if available_metrics:

                metric_names = {
                    "ausbeute": "Gesamtausbeute",
                    "tds_produkt": "TDS im Produkt",
                    "e_gesamt": "Spezifischer Energiebedarf",
                    "v_sole": "Konzentratstrom",
                    "tds_sole": "TDS in der Sole",
                    "v_produkt": "Produktwasserstrom",
                }

                selected_study_metric = st.selectbox(
                    "Ergebniskennzahl",
                    available_metrics,
                    format_func=lambda x: metric_names.get(x, x),
                    key="study_metric",
                )

                x_col = st.session_state.get("parameterstudie_key")

                if x_col not in studie_df.columns:
                    x_col = studie_df.columns[0]

                fig = px.line(
                    studie_df,
                    x=x_col,
                    y=selected_study_metric,
                    markers=True,
                )

                fig.update_layout(
                    template="plotly_white",
                    margin=dict(l=10, r=10, t=25, b=10),
                    xaxis_title=st.session_state.get("parameterstudie_label", ""),
                    yaxis_title=metric_names.get(
                        selected_study_metric,
                        selected_study_metric,
                    ),
                    font=dict(family="DM Sans", color="#52657a"),
                )

                st.plotly_chart(fig, use_container_width=True)

            st.markdown("**Datentabelle**")

            st.dataframe(
                studie_df,
                use_container_width=True,
                hide_index=True,
            )

            csv = studie_df.to_csv(index=False).encode("utf-8-sig")

            st.download_button(
                "Parameterstudie als CSV herunterladen",
                data=csv,
                file_name="parameterstudie.csv",
                mime="text/csv",
            )


# ============================================================
# FOOTER
# ============================================================

st.markdown("""
<div class="footer-note">
    Brackwasser-Aufbereitung · Prozesssimulation · UO / NF / FCDI
</div>
""", unsafe_allow_html=True)
