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

    .svg-card {
        background: #FFFFFF;
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 14px;
        overflow-x: auto;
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
# 2. HILFSFUNKTIONEN & CACHING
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

    if dar is not None and hasattr(dar, "fmt_de"):
        try:
            return dar.fmt_de(value, stellen=stellen)
        except Exception:
            pass

    if value is None:
        return "–"

    try:
        num = float(value)
        if not np.isfinite(num):
            return "–"

        return (
            f"{num:,.{stellen}f}"
            .replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )
    except (TypeError, ValueError):
        return "–"


def metric_safe(container, label, value, unit=""):
    """Kennzahl sicher anzeigen."""

    container.metric(label, f"{value} {unit}".strip())


def csv_export(df):
    """CSV-Datei mit deutschem Zahlenformat erzeugen."""

    return df.to_csv(
        index=False,
        sep=";",
        decimal=",",
    ).encode("utf-8-sig")


def aktive_stufen(variante):
    """Ermitteln, welche Verfahrensstufen aktiv sind."""

    p = sim.mit_variante(sim.standard_parameter(), variante)
    if not isinstance(p, dict):
        p = {}

    return {
        "uo": True,
        "nf": bool(p.get("nf", False)),
        "fcdi": bool(p.get("fcdi", False)),
    }


@st.cache_data(show_spinner=False)
def simuliere_cached(parameter_tuple):
    """Gecachte Berechnung über ein serialisierbares Tupel."""

    parameter = dict(parameter_tuple)
    return sim.simuliere(parameter)


def sichere_berechnung(parameter):
    """Simulation mit Typ- und Fehlerprüfung."""

    if not isinstance(parameter, dict):
        return None, "Ungültiger Parametersatz (kein Dictionary)."

    try:
        param_key = tuple(sorted(parameter.items()))
        ergebnis = simuliere_cached(param_key)

        if not isinstance(ergebnis, dict):
            return None, "Der Rechenkern hat kein gültiges Ergebnis-Dictionary geliefert."

        if "kenn" not in ergebnis or "df" not in ergebnis:
            return None, "Das Ergebnis enthält nicht die erwarteten Schlüssel ('kenn', 'df')."

        return ergebnis, None

    except Exception as exc:
        return None, str(exc)


def normalisiere_vergleich(rohdaten):
    """Stellt sicher, dass der Variantenvergleich immer als Dict[str, dict] vorliegt."""

    if isinstance(rohdaten, dict):
        sauber = {}
        for var_name, eintrag in rohdaten.items():
            if isinstance(eintrag, dict):
                sauber[str(var_name)] = eintrag
            else:
                sauber[str(var_name)] = {
                    "fehler": f"Ungültiger Varianteneintrag vom Typ '{type(eintrag).__name__}'.",
                    "warnungen": [f"Ungültiger Varianteneintrag für '{var_name}'."],
                }
        return sauber

    if isinstance(rohdaten, (list, tuple)):
        sauber = {}
        for idx, eintrag in enumerate(rohdaten):
            if isinstance(eintrag, dict) and "Variante" in eintrag:
                sauber[str(eintrag["Variante"])] = eintrag
            elif (
                isinstance(eintrag, (list, tuple))
                and len(eintrag) == 2
                and isinstance(eintrag[1], dict)
            ):
                sauber[str(eintrag[0])] = eintrag[1]
            else:
                sauber[f"Eintrag_{idx}"] = {
                    "fehler": "Listeneintrag konnte nicht als Variante erkannt werden.",
                    "warnungen": [],
                }
        return sauber

    return {}


@st.cache_data(show_spinner=False)
def berechne_vergleich_cached(basis_tuple, varianten_namen):
    """Varianten einzeln berechnen und immer ein sicheres Dict zurückgeben."""

    basis = dict(basis_tuple)
    ergebnisse = {}

    for name in varianten_namen:
        p_variante = sim.mit_variante(basis, name)
        ergebnis, fehler = sichere_berechnung(p_variante)

        if ergebnis is not None:
            ergebnisse[str(name)] = ergebnis
        else:
            ergebnisse[str(name)] = {
                "fehler": fehler or "Unbekannter Fehler",
                "warnungen": [fehler or "Unbekannter Fehler"],
            }

    return ergebnisse


def sichere_vergleich(parameter):
    """Öffentlicher Einstieg für den Variantenvergleich mit Typ-Garantie."""

    if not isinstance(parameter, dict):
        return {}

    varianten_dict = getattr(sim, "VARIANTEN", None)
    if not isinstance(varianten_dict, dict):
        return {}

    basis_key = tuple(sorted(parameter.items()))
    varianten_namen = tuple(varianten_dict.keys())
    roh = berechne_vergleich_cached(basis_key, varianten_namen)
    return normalisiere_vergleich(roh)


def sicheres_svg(ergebnis):
    """Erzeugt das Prozessfließbild über darstellung.build_svg() geschützt."""

    if dar is None or not hasattr(dar, "build_svg"):
        return None, "Modul 'darstellung.py' oder Funktion 'build_svg' nicht verfügbar."

    if not isinstance(ergebnis, dict):
        return None, "Kein gültiges Simulationsergebnis für das Fließbild vorhanden."

    try:
        svg_code = dar.build_svg(ergebnis)
        if not isinstance(svg_code, str) or "<svg" not in svg_code:
            return None, "build_svg() hat keinen gültigen SVG-String geliefert."
        return svg_code, None
    except Exception as exc:
        return None, f"Fließbild konnte nicht gezeichnet werden: {exc}"


def format_dataframe(df, spalten, stellen=2):
    """Numerische Tabellenspalten lesbar formatieren."""

    if not isinstance(df, pd.DataFrame):
        return pd.DataFrame()

    result = df.copy()
    for col in spalten:
        if col in result.columns:
            result[col] = result[col].map(
                lambda x: fmt_de(x, stellen) if pd.notna(x) else "–"
            )
    return result


def finde_wert(mapping, kandidaten):
    """Sucht den ersten vorhandenen, nicht-leeren Wert in einem Dict."""

    if not isinstance(mapping, dict):
        return None

    for key in kandidaten:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def vergleiche_als_dataframe(vergleich_daten):
    """Wandelt einen abgesicherten Variantenvergleich in ein DataFrame um."""

    gesichert = normalisiere_vergleich(vergleich_daten)
    zeilen = []

    for var_name, eintrag in gesichert.items():
        if not isinstance(eintrag, dict):
            continue

        if "fehler" in eintrag:
            zeilen.append(
                {
                    "Variante": var_name,
                    "Status": f"Fehler: {eintrag['fehler']}",
                }
            )
            continue

        k = eintrag.get("kenn")
        if not isinstance(k, dict):
            k = {}

        e_spez = k.get("e_spez") if isinstance(k.get("e_spez"), dict) else {}

        zeilen.append(
            {
                "Variante": var_name,
                "Status": "OK",
                "Ausbeute (%)": finde_wert(k, ["ausbeute", "ausbeute_gesamt_pct"]),
                "Produkt-TDS (mg/L)": finde_wert(k, ["tds_produkt", "produkt_tds_mg_l"]),
                "Spez. Energie (kWh/m³)": finde_wert(
                    k, ["sec_kwh_m3", "spez_energie_kwh_m3", "e_spez", "sec"]
                )
                or e_spez.get("gesamt"),
                "Stromkosten (€/m³)": finde_wert(
                    k, ["stromkosten_eur_m3", "kosten_eur_m3", "c_strom_m3"]
                ),
            }
        )

    return pd.DataFrame(zeilen)


def baue_stoffstrom_chart(dataframe):
    """Erstellt ein Diagramm aus numerischen Spalten der Bilanz-Tabelle."""

    if not isinstance(dataframe, pd.DataFrame) or dataframe.empty:
        return None

    num_cols = list(dataframe.select_dtypes(include=[np.number]).columns)
    if not num_cols:
        return None

    cat_cols = [c for c in dataframe.columns if c not in num_cols]
    y_cols = num_cols[:4]

    if cat_cols:
        fig = px.bar(
            dataframe,
            x=cat_cols[0],
            y=y_cols,
            barmode="group",
            title="Bilanz- und Stromgrößen",
        )
    else:
        fig = px.line(
            dataframe,
            y=y_cols,
            markers=True,
            title="Verlauf der numerischen Bilanzgrößen",
        )

    fig.update_layout(
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        margin=dict(t=45, r=20, b=35, l=20),
        legend_title_text="",
    )
    return fig


def baue_varianten_chart(vergleich_df):
    """Erstellt ein Balkendiagramm zum Variantenvergleich."""

    if not isinstance(vergleich_df, pd.DataFrame) or vergleich_df.empty:
        return None

    if "Status" not in vergleich_df.columns or "Variante" not in vergleich_df.columns:
        return None

    ok_df = vergleich_df[vergleich_df["Status"] == "OK"].copy()
    if ok_df.empty:
        return None

    ziel_spalten = [
        col
        for col in [
            "Ausbeute (%)",
            "Produkt-TDS (mg/L)",
            "Spez. Energie (kWh/m³)",
            "Stromkosten (€/m³)",
        ]
        if col in ok_df.columns and pd.to_numeric(ok_df[col], errors="coerce").notna().any()
    ]

    if not ziel_spalten:
        return None

    fig = go.Figure()
    for col in ziel_spalten:
        fig.add_trace(
            go.Bar(
                name=col,
                x=ok_df["Variante"],
                y=pd.to_numeric(ok_df[col], errors="coerce"),
            )
        )

    fig.update_layout(
        barmode="group",
        title="Variantenvergleich ausgewählter Kennzahlen",
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        margin=dict(t=45, r=20, b=35, l=20),
    )
    return fig


# ============================================================
# 3. PASSWORTSCHUTZ
# ============================================================

if not check_password():
    st.stop()


# ============================================================
# 4. KOPFBEREICH & BEDIENUNG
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
        5. Varianten vergleichen.

        ### Anlagenkonzepte
        - UO (Bestand)
        - UO + NF
        - UO + FCDI
        - UO + NF + FCDI
        """
    )


# ============================================================
# 5. SIDEBAR
# ============================================================

p_default = sim.standard_parameter()
varianten = list(sim.VARIANTEN.keys())

if p_default.get("variante") not in varianten:
    raise ValueError(
        "Die Standardvariante aus simulation.py ist nicht in "
        "sim.VARIANTEN enthalten."
    )

with st.sidebar:
    st.header("Simulationseingaben")

    if st.button("Standardwerte wiederherstellen", use_container_width=True):
        for key in list(st.session_state.keys()):
            if key.startswith("bw_"):
                del st.session_state[key]
        st.rerun()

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
            name
            for name, ist_aktiv in [
                ("UO", aktiv["uo"]),
                ("NF", aktiv["nf"]),
                ("FCDI", aktiv["fcdi"]),
            ]
            if ist_aktiv
        )
    )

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

    with st.expander("UO – Umkehrosmose", expanded=True):
        y_uo = st.slider(
            "UO-Ausbeute (%)",
            1.0,
            99.0,
            float(p_default["y_uo"]),
            1.0,
            key="bw_y_uo",
        )

    with st.expander("NF – Nanofiltration", expanded=aktiv["nf"]):
        druck_interp = st.checkbox(
            "Druck-Interpolation verwenden",
            value=bool(p_default.get("druck_interpolation", False)),
            key="bw_druck_interp",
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
            float(p_default.get("nf_perm_produkt_anteil", 0.0)),
            5.0,
            key="bw_nf_perm_prod_anteil",
            disabled=not aktiv["nf"],
        )
        nf_modul = st.selectbox(
            "NF-Modul / Regression",
            ["A", "B"],
            index=0 if p_default.get("nf_modul", "A") == "A" else 1,
            key="bw_nf_modul",
            disabled=not aktiv["nf"],
        )
        nf_energie_basis = st.selectbox(
            "Bezugsbasis NF-Energie",
            ["zulauf", "permeat"],
            index=["zulauf", "permeat"].index(p_default.get("nf_energie_basis", "zulauf")),
            format_func=lambda x: "NF-Zulauf" if x == "zulauf" else "NF-Permeat",
            key="bw_nf_energie_basis",
            disabled=not aktiv["nf"],
        )

    with st.expander("FCDI – kapazitive Deionisation", expanded=aktiv["fcdi"]):
        y_fcdi = st.slider(
            "FCDI-Ausbeute (%)",
            1.0,
            99.0,
            float(p_default["y_fcdi"]),
            1.0,
            key="bw_y_fcdi",
            disabled=not aktiv["fcdi"],
        )

    with st.expander("Energie, Bilanzierung und Modell", expanded=False):
        eta_pumpe = (
            st.slider(
                "Pumpenwirkungsgrad (%)",
                10,
                100,
                int(round(float(p_default["eta_pumpe"]) * 100)),
                1,
                key="bw_eta_pumpe",
            )
            / 100.0
        )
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
                "Physikalisch konsistent" if x == "korrekt" else "Excel-Nachrechnung"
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
# 6. PARAMETER & BERECHNUNG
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

p_einzel = sim.mit_variante(p_basis, variante)

with st.spinner("Simulation wird berechnet ..."):
    res, fehler = sichere_berechnung(p_einzel)

if fehler:
    st.error(f"Die Simulation konnte nicht berechnet werden: {fehler}")
    st.stop()

kenn = res.get("kenn") if isinstance(res.get("kenn"), dict) else {}
df = res.get("df") if isinstance(res.get("df"), pd.DataFrame) else pd.DataFrame()
e_spez = kenn.get("e_spez") if isinstance(kenn.get("e_spez"), dict) else {}

with st.spinner("Variantenvergleich wird berechnet ..."):
    vergleich = sichere_vergleich(p_basis)


# ============================================================
# 7. ERGEBNISDARSTELLUNG
# ============================================================

warnungen = []
if isinstance(res.get("warnungen"), list):
    warnungen.extend(str(w) for w in res["warnungen"])

for var_name, eintrag in vergleich.items():
    if isinstance(eintrag, dict) and isinstance(eintrag.get("warnungen"), list):
        for w in eintrag["warnungen"]:
            warnungen.append(f"{var_name}: {w}")

if warnungen:
    with st.expander(f"Hinweise und Modellwarnungen ({len(warnungen)})", expanded=False):
        for w in warnungen:
            st.warning(w)

tab_einzel, tab_vergleich, tab_daten = st.tabs(
    ["Einzelauswertung", "Variantenvergleich", "Bilanzdaten & Export"]
)

with tab_einzel:
    st.subheader(f"Kennzahlen – Variante: {variante}")

    k1, k2, k3, k4 = st.columns(4)
    metric_safe(
        k1,
        "Ausbeute gesamt",
        fmt_de(finde_wert(kenn, ["ausbeute", "ausbeute_gesamt_pct"]), 1),
        "%",
    )
    metric_safe(
        k2,
        "Produkt-TDS",
        fmt_de(finde_wert(kenn, ["tds_produkt", "produkt_tds_mg_l"]), 1),
        "mg/L",
    )
    metric_safe(
        k3,
        "Spez. Energie",
        fmt_de(
            finde_wert(kenn, ["sec_kwh_m3", "spez_energie_kwh_m3", "sec"])
            or e_spez.get("gesamt"),
            2,
        ),
        "kWh/m³",
    )
    metric_safe(
        k4,
        "Spez. Stromkosten",
        fmt_de(finde_wert(kenn, ["stromkosten_eur_m3", "kosten_eur_m3", "c_strom_m3"]), 3),
        "€/m³",
    )

    st.divider()
    st.subheader("Prozessfließbild")

    svg_code, svg_fehler = sicheres_svg(res)
    if svg_code:
        st.markdown(
            f'<div class="svg-card">{svg_code}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.info(svg_fehler or "Kein Prozessfließbild verfügbar.")

    st.divider()

    chart_stoff = baue_stoffstrom_chart(df)
    if chart_stoff is not None:
        st.plotly_chart(chart_stoff, use_container_width=True)

    with st.expander("Alle berechneten Kennzahlen anzeigen"):
        if kenn:
            kenn_df = pd.DataFrame(
                [
                    {
                        "Kennzahl": str(k),
                        "Wert": fmt_de(v, 4) if isinstance(v, (int, float, np.number)) else str(v),
                    }
                    for k, v in kenn.items()
                ]
            )
            st.dataframe(kenn_df, use_container_width=True, hide_index=True)
        else:
            st.info("Keine Kennzahlen vorhanden.")

with tab_vergleich:
    st.subheader("Vergleich aller Anlagenvarianten")

    v_df = vergleiche_als_dataframe(vergleich)
    if v_df.empty:
        st.info("Keine Vergleichsdaten verfügbar.")
    else:
        chart_var = baue_varianten_chart(v_df)
        if chart_var is not None:
            st.plotly_chart(chart_var, use_container_width=True)

        num_cols = [c for c in v_df.columns if c not in ("Variante", "Status")]
        st.dataframe(
            format_dataframe(v_df, num_cols, stellen=2),
            use_container_width=True,
            hide_index=True,
        )

with tab_daten:
    st.subheader("Bilanz-Tabelle und CSV-Export")

    if not df.empty:
        st.dataframe(df, use_container_width=True)
        st.download_button(
            label="Bilanzdaten als CSV herunterladen",
            data=csv_export(df),
            file_name=f"brackwasser_{variante.lower().replace(' ', '_')}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
        st.info("Keine Tabellendaten (`df`) zur Anzeige vorhanden.")
