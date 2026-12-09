# -*- coding: utf-8 -*-
"""
Streamlit-App: Brackwasser-Aufbereitung

Benötigte Dateien:
    app.py
    simulation.py
    darstellung.py (optional)

Start:
    streamlit run app.py
"""

import hmac
import os

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import simulation as sim

try:
    import darstellung as dar
except ImportError:
    dar = None


# ============================================================
# 1. SEITENKONFIGURATION UND DESIGN
# ============================================================

st.set_page_config(
    page_title="Brackwasser-Aufbereitung",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');

    :root {
        --primary: #176B87;
        --primary-light: #E8F3F7;
        --accent: #38A3A5;
        --background: #F5F8FA;
        --surface: #FFFFFF;
        --border: #E2E9ED;
        --text: #20313B;
        --muted: #71818A;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        background: var(--background);
        color: var(--text);
    }

    .block-container {
        max-width: 1500px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3 {
        color: var(--text);
        letter-spacing: -0.035em;
    }

    h1 {
        font-weight: 700;
        font-size: 2.15rem;
    }

    h2 {
        font-weight: 650;
        font-size: 1.45rem;
    }

    h3 {
        font-weight: 600;
        font-size: 1.1rem;
    }

    [data-testid="stSidebar"] {
        background: #FFFFFF;
        border-right: 1px solid var(--border);
    }

    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: var(--primary);
    }

    [data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 17px 18px;
        box-shadow: 0 2px 7px rgba(24, 55, 70, 0.035);
    }

    [data-testid="stMetricLabel"] {
        color: var(--muted);
        font-size: 0.84rem;
        font-weight: 500;
    }

    [data-testid="stMetricValue"] {
        color: var(--primary);
        font-size: 1.65rem;
        font-weight: 700;
    }

    div[data-testid="stExpander"] {
        background: #FFFFFF;
        border: 1px solid var(--border);
        border-radius: 11px;
    }

    div[data-testid="stTabs"] button {
        font-weight: 600;
    }

    div[data-testid="stTabs"] button[aria-selected="true"] {
        color: var(--primary);
        border-bottom-color: var(--primary);
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid var(--border);
        border-radius: 10px;
        overflow: hidden;
    }

    .page-header {
        background: linear-gradient(110deg, #EAF4F7 0%, #F7FAFB 75%);
        border: 1px solid #DCE9EE;
        border-radius: 16px;
        padding: 25px 29px;
        margin-bottom: 24px;
    }

    .page-header h1 {
        margin: 0;
        color: #174D63;
        font-size: 2rem;
    }

    .page-header p {
        color: #617985;
        margin: 7px 0 0 0;
        font-size: 0.98rem;
    }

    .section-label {
        color: var(--muted);
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        margin-bottom: 5px;
    }

    .small-muted {
        color: var(--muted);
        font-size: 0.85rem;
    }

    div.stButton > button,
    div.stDownloadButton > button {
        border-radius: 9px;
        font-weight: 600;
    }

    div.stButton > button[kind="primary"] {
        background: var(--primary);
        border-color: var(--primary);
    }

    hr {
        border-color: var(--border);
    }

    @media (max-width: 768px) {
        .block-container {
            padding-top: 1rem;
        }

        .page-header {
            padding: 19px;
        }

        .page-header h1 {
            font-size: 1.6rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# 2. HILFSFUNKTIONEN
# ============================================================

def hole_passwort():
    """Passwort aus Streamlit Secrets oder Umgebungsvariable lesen."""

    try:
        pw = st.secrets.get("password")
        if pw:
            return str(pw)
    except Exception:
        pass

    return os.environ.get("APP_PASSWORD")


def check_password():
    """Passwortschutz."""

    if st.session_state.get("password_correct", False):
        return True

    soll = hole_passwort()

    st.title("Brackwasser-Aufbereitung")
    st.subheader("Passwortgeschützter Bereich")

    if not soll:
        st.error(
            "Es wurde kein Passwort konfiguriert. "
            "Bitte password in .streamlit/secrets.toml "
            "oder APP_PASSWORD als Umgebungsvariable setzen."
        )
        return False

    with st.form("login_form"):
        pwd = st.text_input("Passwort", type="password")
        submitted = st.form_submit_button(
            "Anmelden",
            use_container_width=True,
        )

    if submitted:
        if hmac.compare_digest(
            pwd.encode("utf-8"),
            soll.encode("utf-8"),
        ):
            st.session_state["password_correct"] = True
            st.rerun()
        else:
            st.error("Das Passwort ist nicht korrekt.")

    return False


def fmt_de(value, stellen=2):
    """Deutsches Zahlenformat."""

    if value is None:
        return "–"

    try:
        value = float(value)

        if not np.isfinite(value):
            return "–"

        return (
            f"{value:,.{stellen}f}"
            .replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )

    except (TypeError, ValueError):
        return "–"


def metric_safe(container, label, value, unit=""):
    """Kennzahl sicher anzeigen."""

    container.metric(
        label,
        f"{value} {unit}".strip(),
    )


def csv_export(df):
    """CSV-Datei mit deutschem Zahlenformat erzeugen."""

    return df.to_csv(
        index=False,
        sep=";",
        decimal=",",
    ).encode("utf-8-sig")


def aktive_stufen(variante):
    """Ermitteln, welche Verfahrensstufen aktiv sind."""

    p = sim.mit_variante(
        sim.standard_parameter(),
        variante,
    )

    return {
        "uo": True,
        "nf": bool(p.get("nf", False)),
        "fcdi": bool(p.get("fcdi", False)),
    }


def sichere_berechnung(parameter):
    """Simulation mit verständlicher Fehlerbehandlung."""

    try:
        ergebnis = sim.simuliere(parameter)

        if ergebnis is None:
            raise ValueError(
                "Der Rechenkern hat kein Ergebnis geliefert."
            )

        if "kenn" not in ergebnis or "df" not in ergebnis:
            raise ValueError(
                "Das Ergebnis enthält nicht die erwarteten Daten."
            )

        return ergebnis, None

    except Exception as exc:
        return None, str(exc)


def sichere_vergleich(parameter):
    """Varianten einzeln berechnen, damit Einzelfehler isoliert bleiben."""

    ergebnisse = {}

    for name in sim.VARIANTEN.keys():
        p_variante = sim.mit_variante(parameter, name)
        ergebnis, fehler = sichere_berechnung(p_variante)

        if ergebnis is not None:
            ergebnisse[name] = ergebnis
        else:
            ergebnisse[name] = {
                "fehler": fehler,
                "warnungen": [fehler],
            }

    return ergebnisse


def format_dataframe(df, spalten, stellen=2):
    """Numerische Tabellenspalten lesbar formatieren."""

    result = df.copy()

    for col in spalten:
        if col in result.columns:
            result[col] = result[col].map(
                lambda x: fmt_de(x, stellen)
                if pd.notna(x)
                else "–"
            )

    return result


# ============================================================
# 3. PASSWORTSCHUTZ
# ============================================================

if not check_password():
    st.stop()


# ============================================================
# 4. KOPFBEREICH
# ============================================================

st.markdown(
    """
    <div class="page-header">
        <div class="section-label">Verfahrenssimulation</div>
        <h1>Brackwasser-Aufbereitung</h1>
        <p>
            Simulation und Vergleich von Umkehrosmose (UO),
            Nanofiltration (NF) und kapazitiver Deionisation (FCDI)
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander("Bedienung und Modellübersicht"):

    st.markdown(
        """
        ### Bedienung

        1. Rohwasserparameter einstellen.
        2. Anlagenkonzept auswählen.
        3. Betriebsparameter anpassen.
        4. Ergebnisse und Stoffstrombilanzen untersuchen.
        5. Varianten vergleichen oder Parameterstudien durchführen.

        ### Anlagenkonzepte

        - UO (Bestand)
        - UO + NF
        - UO + FCDI
        - UO + NF + FCDI

        Die Berechnung verwendet die im Rechenkern hinterlegten
        Regressionsmodelle und Stoffbilanzgleichungen.

        Ergebnisse außerhalb der Modellgültigkeitsbereiche
        sind entsprechend zu bewerten.
        """
    )


# ============================================================
# 5. SIDEBAR
# ============================================================

p_default = sim.standard_parameter()
varianten = list(sim.VARIANTEN.keys())

if p_default["variante"] not in varianten:
    raise ValueError(
        "Die Standardvariante aus simulation.py ist nicht in "
        "sim.VARIANTEN enthalten."
    )


with st.sidebar:

    st.header("Simulationseingaben")

    if st.button(
        "Standardwerte wiederherstellen",
        use_container_width=True,
    ):
        for key in list(st.session_state.keys()):
            if key.startswith("bw_"):
                del st.session_state[key]

        st.rerun()

    # --------------------------------------------------------
    # Anlagenkonzept
    # --------------------------------------------------------

    st.subheader("Anlagenkonzept")

    variante = st.selectbox(
        "Anlagenvariante",
        varianten,
        index=varianten.index(p_default["variante"]),
        key="bw_variante",
    )

    aktiv = aktive_stufen(variante)

    st.caption(
        "Aktive Stufen: "
        + " · ".join(
            [
                name
                for name, ist_aktiv in [
                    ("UO", aktiv["uo"]),
                    ("NF", aktiv["nf"]),
                    ("FCDI", aktiv["fcdi"]),
                ]
                if ist_aktiv
            ]
        )
    )

    # --------------------------------------------------------
    # Rohwasser
    # --------------------------------------------------------

    st.subheader("Rohwasser")

    v_feed = st.number_input(
        "Rohwasser-Volumenstrom (m³/h)",
        min_value=0.1,
        max_value=10000.0,
        value=float(p_default["v_feed"]),
        step=0.5,
        key="bw_v_feed",
    )

    tds_feed = st.number_input(
        "Rohwasser-TDS (mg/L)",
        min_value=1.0,
        max_value=100000.0,
        value=float(p_default["tds_feed"]),
        step=100.0,
        key="bw_tds_feed",
    )

    so4_feed = st.number_input(
        "Rohwasser-Sulfat (mg/L)",
        min_value=0.0,
        max_value=100000.0,
        value=float(p_default["so4_feed"]),
        step=25.0,
        key="bw_so4_feed",
    )

    # --------------------------------------------------------
    # UO
    # --------------------------------------------------------

    with st.expander("UO – Umkehrosmose", expanded=True):

        y_uo = st.slider(
            "UO-Ausbeute (%)",
            1.0,
            99.0,
            float(p_default["y_uo"]),
            1.0,
            key="bw_y_uo",
        )

    # --------------------------------------------------------
    # NF
    # --------------------------------------------------------

    with st.expander(
        "NF – Nanofiltration",
        expanded=aktiv["nf"],
    ):

        druck_interp = st.checkbox(
            "Druck-Interpolation verwenden",
            value=bool(
                p_default.get("druck_interpolation", False)
            ),
            key="bw_druck_interp",
            help=(
                "Druckabhängige NF-Kennwerte werden aus "
                "den hinterlegten Messpunkten abgeleitet."
            ),
            disabled=not aktiv["nf"],
        )

        p_nf = st.number_input(
            "NF-Zulaufdruck (bar)",
            min_value=0.0,
            max_value=100.0,
            value=float(p_default["p_nf"]),
            step=0.5,
            key="bw_p_nf",
            disabled=not aktiv["nf"],
        )

        y_nf = st.slider(
            "NF-Ausbeute (%)",
            1.0,
            99.0,
            float(p_default["y_nf"]),
            1.0,
            key="bw_y_nf",
            disabled=(not aktiv["nf"] or druck_interp),
        )

        nf_perm_prod_anteil = st.slider(
            "NF-Permeat im Produktstrom (%)",
            0.0,
            100.0,
            float(
                p_default.get(
                    "nf_perm_produkt_anteil",
                    0.0,
                )
            ),
            5.0,
            key="bw_nf_perm_prod_anteil",
            disabled=not aktiv["nf"],
            help=(
                "0 % bedeutet vollständige Rückführung in den Zulauf. "
                "100 % bedeutet vollständige Einleitung ins Produkt."
            ),
        )

        nf_modul = st.selectbox(
            "NF-Modul / Regression",
            ["A", "B"],
            index=0 if p_default["nf_modul"] == "A" else 1,
            key="bw_nf_modul",
            disabled=not aktiv["nf"],
        )

        nf_energie_basis = st.selectbox(
            "Bezugsbasis NF-Energie",
            ["zulauf", "permeat"],
            index=[
                "zulauf",
                "permeat",
            ].index(p_default["nf_energie_basis"]),
            format_func=lambda x: (
                "NF-Zulauf" if x == "zulauf" else "NF-Permeat"
            ),
            key="bw_nf_energie_basis",
            disabled=not aktiv["nf"],
        )

    # --------------------------------------------------------
    # FCDI
    # --------------------------------------------------------

    with st.expander(
        "FCDI – kapazitive Deionisation",
        expanded=aktiv["fcdi"],
    ):

        y_fcdi = st.slider(
            "FCDI-Ausbeute (%)",
            1.0,
            99.0,
            float(p_default["y_fcdi"]),
            1.0,
            key="bw_y_fcdi",
            disabled=not aktiv["fcdi"],
        )

    # --------------------------------------------------------
    # Energie und Modell
    # --------------------------------------------------------

    with st.expander(
        "Energie, Bilanzierung und Modell",
        expanded=False,
    ):

        eta_pumpe = st.slider(
            "Pumpenwirkungsgrad (%)",
            10,
            100,
            int(round(p_default["eta_pumpe"] * 100)),
            1,
            key="bw_eta_pumpe",
        ) / 100.0

        strompreis = st.number_input(
            "Strompreis (€/kWh)",
            min_value=0.0,
            max_value=10.0,
            value=float(p_default["strompreis"]),
            step=0.01,
            format="%.3f",
            key="bw_strompreis",
        )

        bilanz_modus = st.selectbox(
            "Bilanzierungsmodus",
            ["korrekt", "excel"],
            format_func=lambda x: (
                "Physikalisch konsistent"
                if x == "korrekt"
                else "Excel-Nachrechnung"
            ),
            key="bw_bilanz_modus",
        )

        range_modus = st.selectbox(
            "Umgang mit Modellgrenzen",
            ["extrapolieren", "streng"],
            format_func=lambda x: (
                "Extrapolation mit Warnung"
                if x == "extrapolieren"
                else "Streng – außerhalb nicht berechnen"
            ),
            key="bw_range_modus",
        )


# ============================================================
# 6. PARAMETER ZUSAMMENSTELLEN
# ============================================================

p_basis = dict(p_default)

p_basis.update(
    {
        "variante": variante,
        "v_feed": float(v_feed),
        "tds_feed": float(tds_feed),
        "so4_feed": float(so4_feed),
        "y_uo": float(y_uo),
        "y_nf": float(y_nf),
        "p_nf": float(p_nf),
        "nf_perm_produkt_anteil": float(nf_perm_prod_anteil),
        "druck_interpolation": bool(druck_interp),
        "y_fcdi": float(y_fcdi),
        "eta_pumpe": float(eta_pumpe),
        "nf_modul": nf_modul,
        "nf_energie_basis": nf_energie_basis,
        "strompreis": float(strompreis),
        "bilanz_modus": bilanz_modus,
        "range_modus": range_modus,
    }
)

p_einzel = sim.mit_variante(
    p_basis,
    variante,
)


# ============================================================
# 7. BERECHNUNG
# ============================================================

with st.spinner("Simulation wird berechnet ..."):
    res, fehler = sichere_berechnung(p_einzel)

if fehler:
    st.error("Die Simulation konnte nicht berechnet werden.")
    st.exception(RuntimeError(fehler))
    st.stop()

kenn = res["kenn"]
df = res["df"]

with st.spinner("Variantenvergleich wird berechnet ..."):
    vergleich = sichere_vergleich(p_basis)
