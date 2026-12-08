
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
# 1. SEITENKONFIGURATION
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
    .block-container {
        padding-top: 1.3rem;
        padding-bottom: 2rem;
        max-width: 1600px;
    }

    [data-testid="stMetric"] {
        background: #f7f9fb;
        border: 1px solid #e4e9ef;
        padding: 14px;
        border-radius: 12px;
    }

    div[data-testid="stExpander"] {
        border: 1px solid #e4e9ef;
        border-radius: 10px;
    }

    .small-muted {
        color: #667085;
        font-size: 0.85rem;
    }

    h1 {
        letter-spacing: -0.5px;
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
        pwd = st.text_input(
            "Passwort",
            type="password",
        )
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
            raise ValueError("Der Rechenkern hat kein Ergebnis geliefert.")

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

        p_variante = sim.mit_variante(
            parameter,
            name,
        )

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

st.title("Brackwasser-Aufbereitung")

st.caption(
    "Verfahrenssimulation für Umkehrosmose (UO), "
    "Nanofiltration (NF) und kapazitive Deionisation (FCDI)"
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
            help="Druckabhängige NF-Kennwerte werden aus den hinterlegten Messpunkten abgeleitet.",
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
            disabled=(
                not aktiv["nf"] or druck_interp
            ),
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
            index=(
                0 if p_default["nf_modul"] == "A" else 1
            ),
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
                "NF-Zulauf"
                if x == "zulauf"
                else "NF-Permeat"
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
            int(
                round(
                    p_default["eta_pumpe"] * 100
                )
            ),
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
        "nf_perm_produkt_anteil": float(
            nf_perm_prod_anteil
        ),
        "druck_interpolation": bool(
            druck_interp
        ),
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

    res, fehler = sichere_berechnung(
        p_einzel
    )

if fehler:

    st.error(
        "Die Simulation konnte nicht berechnet werden."
    )

    st.exception(
        RuntimeError(fehler)
    )

    st.stop()


kenn = res["kenn"]
df = res["df"]

# Varianten separat berechnen.
with st.spinner("Variantenvergleich wird berechnet ..."):

    vergleich = sichere_vergleich(p_basis)


# ============================================================
# 8. PROZESSFLIESSBILD
# ============================================================

st.subheader(
    f"Prozessfließbild – {variante}"
)

if dar is not None and hasattr(dar, "build_svg"):

    try:

        svg = dar.build_svg(res)

        components.html(
            svg,
            height=470,
            scrolling=True,
        )

    except Exception as exc:

        st.warning(
            f"Das Prozessfließbild konnte nicht erzeugt werden: {exc}"
        )

else:

    st.info(
        "Die Datei darstellung.py ist nicht vorhanden. "
        "Die Simulation funktioniert trotzdem."
    )


# ============================================================
# 9. ERGEBNISÜBERSICHT
# ============================================================

st.subheader("Ergebnisübersicht")

k1, k2, k3, k4 = st.columns(4)

metric_safe(
    k1,
    "Produktwasser",
    fmt_de(kenn["v_produkt"], 2),
    "m³/h",
)

metric_safe(
    k2,
    "Produktwasser-TDS",
    fmt_de(kenn["tds_produkt"], 1),
    "mg/L",
)

metric_safe(
    k3,
    "Gesamtausbeute",
    fmt_de(kenn["ausbeute"], 1),
    "%",
)

metric_safe(
    k4,
    "Gesamtrückhalt TDS",
    fmt_de(kenn["rueckhalt_gesamt"], 1),
    "%",
)


k5, k6, k7, k8 = st.columns(4)

metric_safe(
    k5,
    "Spezifischer Energiebedarf",
    fmt_de(kenn["e_spez"]["gesamt"], 3),
    "kWh/m³",
)

metric_safe(
    k6,
    "Elektrische Leistung",
    fmt_de(kenn["leistung_kw"], 2),
    "kW",
)

metric_safe(
    k7,
    "Sole-Volumenstrom",
    fmt_de(kenn["v_sole"], 2),
    "m³/h",
)

metric_safe(
    k8,
    "Energiekosten",
    fmt_de(kenn["energiekosten_ct_m3"], 2),
    "ct/m³",
)


if not kenn.get("gueltig", True):

    st.error(
        "Mindestens eine zentrale Ergebnisgröße ist "
        "nicht berechenbar. Bitte Warnungen prüfen."
    )


# Modellwarnungen kompakt darstellen.

warnungen = res.get("warnungen", [])

if warnungen:

    with st.expander(
        f"Modellwarnungen ({len(warnungen)})",
        expanded=False,
    ):

        for warnung in warnungen:
            st.warning(warnung)

else:

    st.success(
        "Keine Modell-Gültigkeitsbereichswarnungen."
    )


# ============================================================
# 10. REGISTERKARTEN
# ============================================================

tab_einzel, tab_vergleich, tab_studie = st.tabs(
    [
        "Einzelkonzept",
        "Variantenvergleich",
        "Parameterstudie",
    ]
)


# ============================================================
# TAB 1: EINZELKONZEPT
# ============================================================

with tab_einzel:

    st.subheader("Stoffstrombilanz")

    anzeige = df.copy()

    numerische_spalten = [
        "Volumenstrom (m³/h)",
        "TDS (mg/L)",
        "Sulfat (mg/L)",
        "TDS-Fracht (g/h)",
    ]

    anzeige = format_dataframe(
        anzeige,
        numerische_spalten,
        2,
    )

    st.dataframe(
        anzeige,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Stoffstromtabelle als CSV herunterladen",
        data=csv_export(df),
        file_name="brackwasser_stoffstroeme.csv",
        mime="text/csv",
        key="download_stoffstroeme",
    )

    st.divider()

    # --------------------------------------------------------
    # Volumenströme und TDS
    # --------------------------------------------------------

    c_left, c_right = st.columns(2)

    with c_left:

        st.markdown("#### Volumenströme")

        if (
            "Strom" in df.columns
            and "Volumenstrom (m³/h)" in df.columns
        ):

            fig_v = px.bar(
                df,
                x="Strom",
                y="Volumenstrom (m³/h)",
                text="Volumenstrom (m³/h)",
            )

            fig_v.update_traces(
                texttemplate="%{text:.2f}",
                textposition="outside",
            )

            fig_v.update_layout(
                template="plotly_white",
                height=390,
                xaxis_title="",
                yaxis_title="Volumenstrom (m³/h)",
                margin=dict(
                    l=20,
                    r=20,
                    t=35,
                    b=90,
                ),
            )

            st.plotly_chart(
                fig_v,
                use_container_width=True,
            )

    with c_right:

        st.markdown("#### TDS-Konzentrationen")

        if (
            "Strom" in df.columns
            and "TDS (mg/L)" in df.columns
        ):

            df_tds = df[
                df["TDS (mg/L)"].notna()
            ].copy()

            fig_tds = px.bar(
                df_tds,
                x="Strom",
                y="TDS (mg/L)",
                text="TDS (mg/L)",
            )

            fig_tds.update_traces(
                texttemplate="%{text:,.0f}",
                textposition="outside",
            )

            fig_tds.update_layout(
                template="plotly_white",
                height=390,
                xaxis_title="",
                yaxis_title="TDS (mg/L)",
                margin=dict(
                    l=20,
                    r=20,
                    t=35,
                    b=90,
                ),
            )

            st.plotly_chart(
                fig_tds,
                use_container_width=True,
            )

    st.divider()

    # --------------------------------------------------------
    # Energieaufteilung
    # --------------------------------------------------------

    st.markdown("#### Energieaufteilung")

    energie = pd.DataFrame(
        {
            "Verfahren": [
                "UO",
                "NF",
                "FCDI",
            ],
            "Leistung (kW)": [
                kenn["p_uo_kw"],
                kenn["p_nf_kw"],
                kenn["p_fcdi_kw"],
            ],
        }
    )

    energie = energie.replace(
        [np.inf, -np.inf],
        np.nan,
    ).dropna()

    energie = energie[
        energie["Leistung (kW)"] >= 0
    ]

    fig_e = px.bar(
        energie,
        x="Verfahren",
        y="Leistung (kW)",
        text="Leistung (kW)",
    )

    fig_e.update_traces(
        texttemplate="%{text:.3f}",
        textposition="outside",
    )

    fig_e.update_layout(
        template="plotly_white",
        height=340,
        xaxis_title="",
        yaxis_title="Leistung (kW)",
    )

    st.plotly_chart(
        fig_e,
        use_container_width=True,
    )

    # --------------------------------------------------------
    # Weitere Kennzahlen
    # --------------------------------------------------------

    st.markdown("#### Weitere Kennzahlen")

    weitere = pd.DataFrame(
        [
            (
                "Produktwasser-Sulfat",
                kenn["so4_produkt"],
                "mg/L",
            ),
            (
                "Sole-TDS",
                kenn["tds_sole"],
                "mg/L",
            ),
            (
                "Sole-Sulfat",
                kenn["so4_sole"],
                "mg/L",
            ),
            (
                "Gesamtrückhalt Sulfat",
                kenn["rueckhalt_so4_gesamt"],
                "%",
            ),
            (
                "NF-Druckerhöhung",
                kenn["dp_nf_boost"],
                "bar",
            ),
            (
                "Iterationen NF-Rezirkulation",
                kenn["iterationen"],
                "–",
            ),
            (
                "Abweichung Wasserbilanz",
                kenn["wasserbilanz_abw"],
                "m³/h",
            ),
            (
                "Abweichung Salzbilanz",
                kenn["salzbilanz_abw"],
                "g/h",
            ),
        ],
        columns=[
            "Kennzahl",
            "Wert",
            "Einheit",
        ],
    )

    weitere["Wert"] = weitere["Wert"].map(
        lambda x: fmt_de(x, 4)
    )

    st.dataframe(
        weitere,
        use_container_width=True,
        hide_index=True,
    )


# ============================================================
# TAB 2: VARIANTENVERGLEICH
# ============================================================

with tab_vergleich:

    st.subheader("Vergleich der Anlagenvarianten")

    st.caption(
        "Alle Anlagenkonzepte werden mit denselben "
        "Rohwasser- und Betriebsparametern berechnet."
    )

    vergleich_zeilen = []

    for name, ergebnis in vergleich.items():

        if "fehler" in ergebnis:

            vergleich_zeilen.append(
                {
                    "Variante": name,
                    "Produktwasser (m³/h)": np.nan,
                    "TDS Produkt (mg/L)": np.nan,
                    "Ausbeute (%)": np.nan,
                    "TDS-Rückhalt (%)": np.nan,
                    "Energie (kWh/m³)": np.nan,
                    "Leistung (kW)": np.nan,
                    "Sole (m³/h)": np.nan,
                    "Energiekosten (ct/m³)": np.nan,
                    "Gültig": "Fehler",
                    "Warnungen": 1,
                }
            )

            continue

        k = ergebnis["kenn"]

        vergleich_zeilen.append(
            {
                "Variante": name,
                "Produktwasser (m³/h)": k["v_produkt"],
                "TDS Produkt (mg/L)": k["tds_produkt"],
                "Ausbeute (%)": k["ausbeute"],
                "TDS-Rückhalt (%)": k["rueckhalt_gesamt"],
                "Energie (kWh/m³)": k["e_spez"]["gesamt"],
                "Leistung (kW)": k["leistung_kw"],
                "Sole (m³/h)": k["v_sole"],
                "Energiekosten (ct/m³)": k["energiekosten_ct_m3"],
                "Gültig": (
                    "Ja"
                    if k.get("gueltig", True)
                    else "Nein"
                ),
                "Warnungen": len(
                    ergebnis.get("warnungen", [])
                ),
            }
        )

    df_vgl = pd.DataFrame(
        vergleich_zeilen
    )

    numerische_vgl = [
        col
        for col in df_vgl.columns
        if col not in [
            "Variante",
            "Gültig",
            "Warnungen",
        ]
    ]

    df_vgl_anzeige = format_dataframe(
        df_vgl,
        numerische_vgl,
        3,
    )

    st.dataframe(
        df_vgl_anzeige,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Variantenvergleich als CSV herunterladen",
        data=csv_export(df_vgl),
        file_name="brackwasser_variantenvergleich.csv",
        mime="text/csv",
        key="download_vgl",
    )

    st.divider()

    # --------------------------------------------------------
    # Vergleichsdiagramme
    # --------------------------------------------------------

    df_plot = df_vgl[
        df_vgl["Gültig"] != "Fehler"
    ].copy()

    c1, c2 = st.columns(2)

    with c1:

        st.markdown("#### Produktwasserqualität")

        if not df_plot.empty:

            fig = px.bar(
                df_plot,
                x="Variante",
                y="TDS Produkt (mg/L)",
                color="Variante",
                text="TDS Produkt (mg/L)",
            )

            fig.update_traces(
                texttemplate="%{text:,.1f}",
                textposition="outside",
            )

            fig.update_layout(
                template="plotly_white",
                showlegend=False,
                xaxis_title="",
                yaxis_title="TDS (mg/L)",
                height=400,
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

    with c2:

        st.markdown("#### Energiebedarf")

        if not df_plot.empty:

            fig = px.bar(
                df_plot,
                x="Variante",
                y="Energie (kWh/m³)",
                color="Variante",
                text="Energie (kWh/m³)",
            )

            fig.update_traces(
                texttemplate="%{text:.3f}",
                textposition="outside",
            )

            fig.update_layout(
                template="plotly_white",
                showlegend=False,
                xaxis_title="",
                yaxis_title="kWh/m³",
                height=400,
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

    # --------------------------------------------------------
    # Warnungen
    # --------------------------------------------------------

    st.markdown("#### Modellwarnungen")

    for name, ergebnis in vergleich.items():

        if "fehler" in ergebnis:

            with st.expander(
                f"{name}: Berechnungsfehler"
            ):
                st.error(ergebnis["fehler"])

        elif ergebnis.get("warnungen"):

            with st.expander(
                f"{name}: {len(ergebnis['warnungen'])} Warnung(en)"
            ):

                for warnung in ergebnis["warnungen"]:
                    st.warning(warnung)

        else:

            st.caption(
                f"{name}: keine Warnungen"
            )


# ============================================================
# TAB 3: PARAMETERSTUDIE
# ============================================================

with tab_studie:

    st.subheader("Parameterstudie")

    st.caption(
        "Untersuche, wie sich die Veränderung eines "
        "Betriebsparameters auf die Ergebnisse auswirkt."
    )

    parameter_optionen = {
        "UO-Ausbeute (%)": (
            "y_uo",
            30.0,
            90.0,
            5.0,
            True,
        ),
        "NF-Ausbeute (%)": (
            "y_nf",
            20.0,
            80.0,
            5.0,
            aktiv["nf"] and not druck_interp,
        ),
        "NF-Zulaufdruck (bar)": (
            "p_nf",
            5.0,
            30.0,
            2.5,
            aktiv["nf"],
        ),
        "NF-Permeat im Produktstrom (%)": (
            "nf_perm_produkt_anteil",
            0.0,
            100.0,
            10.0,
            aktiv["nf"],
        ),
        "FCDI-Ausbeute (%)": (
            "y_fcdi",
            50.0,
            90.0,
            5.0,
            aktiv["fcdi"],
        ),
        "Rohwasser-TDS (mg/L)": (
            "tds_feed",
            500.0,
            15000.0,
            500.0,
            True,
        ),
        "Rohwasser-Volumenstrom (m³/h)": (
            "v_feed",
            1.0,
            100.0,
            5.0,
            True,
        ),
    }

    verfuegbare_parameter = {
        name: daten
        for name, daten in parameter_optionen.items()
        if daten[4]
    }

    if not verfuegbare_parameter:

        st.info(
            "Für diese Anlagenvariante sind keine "
            "Parameterstudien verfügbar."
        )

    else:

        auswahl = st.selectbox(
            "Zu variierender Parameter",
            list(verfuegbare_parameter.keys()),
            key="bw_studie_parameter",
        )

        key, minimum, maximum, schritt, _ = (
            verfuegbare_parameter[auswahl]
        )

        aktueller_wert = float(
            p_einzel[key]
        )

        # Start- und Endwerte passend zum aktuellen Parameter.
        standard_start = max(
            minimum,
            min(
                maximum,
                aktueller_wert - 2 * schritt,
            ),
        )

        standard_ende = max(
            minimum,
            min(
                maximum,
                aktueller_wert + 2 * schritt,
            ),
        )

        if standard_start >= standard_ende:

            standard_start = minimum
            standard_ende = maximum

        c_start, c_ende, c_anzahl = st.columns(3)

        with c_start:

            start_wert = st.number_input(
                "Startwert",
                min_value=float(minimum),
                max_value=float(maximum),
                value=float(standard_start),
                step=float(schritt),
                key="bw_studie_start",
            )

        with c_ende:

            ende_wert = st.number_input(
                "Endwert",
                min_value=float(minimum),
                max_value=float(maximum),
                value=float(standard_ende),
                step=float(schritt),
                key="bw_studie_ende",
            )

        with c_anzahl:

            anzahl = st.slider(
                "Berechnungspunkte",
                3,
                25,
                9,
                1,
                key="bw_studie_anzahl",
            )

        if start_wert >= ende_wert:

            st.warning(
                "Der Endwert muss größer als der Startwert sein."
            )

        else:

            werte = np.linspace(
                start_wert,
                ende_wert,
                anzahl,
            )

            with st.spinner(
                "Parameterstudie wird berechnet ..."
            ):

                studie = sim.parameterstudie(
                    p_einzel,
                    key,
                    werte,
                )

            if studie is None or studie.empty:

                st.warning(
                    "Es konnten keine gültigen "
                    "Studienergebnisse berechnet werden."
                )

            else:

                ergebnis_optionen = {
                    "ausbeute": "Gesamtausbeute (%)",
                    "tds_produkt": "Produktwasser-TDS (mg/L)",
                    "e_gesamt": "Spezifische Energie (kWh/m³)",
                    "v_sole": "Sole-Volumenstrom (m³/h)",
                    "tds_sole": "Sole-TDS (mg/L)",
                    "v_produkt": "Produktwasser-Volumenstrom (m³/h)",
                }

                verfuegbare_ergebnisse = [
                    k
                    for k in ergebnis_optionen
                    if k in studie.columns
                ]

                y_auswahl = st.selectbox(
                    "Ergebnisgröße",
                    verfuegbare_ergebnisse,
                    format_func=lambda x: (
                        ergebnis_optionen[x]
                    ),
                    key="bw_studie_ergebnis",
                )

                plot_df = studie.dropna(
                    subset=[y_auswahl]
                ).copy()

                if not plot_df.empty:

                    fig = px.line(
                        plot_df,
                        x=key,
                        y=y_auswahl,
                        markers=True,
                    )

                    fig.update_layout(
                        template="plotly_white",
                        xaxis_title=auswahl,
                        yaxis_title=ergebnis_optionen[
                            y_auswahl
                        ],
                        height=430,
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True,
                    )

                else:

                    st.warning(
                        "Für diese Parameterkombination "
                        "liegen keine gültigen Werte vor."
                    )

                st.markdown("#### Ergebnisse der Parameterstudie")

                studie_anzeige = format_dataframe(
                    studie,
                    [
                        col
                        for col in studie.columns
                        if col not in [
                            key,
                            "warnungen",
                        ]
                    ],
                    3,
                )

                st.dataframe(
                    studie_anzeige,
                    use_container_width=True,
                    hide_index=True,
                )

                st.download_button(
                    "Parameterstudie als CSV herunterladen",
                    data=csv_export(studie),
                    file_name="brackwasser_parameterstudie.csv",
                    mime="text/csv",
                    key="download_studie",
                )

                # Warnungen aus der Parameterstudie
                if "warnungen" in studie.columns:

                    warnungszeilen = studie[
                        studie["warnungen"].apply(
                            lambda x: bool(x)
                            if isinstance(
                                x,
                                (list, tuple, str),
                            )
                            else False
                        )
                    ]

                    if not warnungszeilen.empty:

                        with st.expander(
                            "Warnungen aus der Parameterstudie"
                        ):

                            for _, zeile in warnungszeilen.iterrows():

                                st.warning(
                                    f"{fmt_de(zeile[key], 2)}: "
                                    f"{zeile['warnungen']}"
                                )


# ============================================================
# 11. FOOTER
# ============================================================

st.divider()

st.caption(
    "Brackwasser-Aufbereitungssimulation | "
    "Die Ergebnisse basieren auf den im Rechenkern "
    "hinterlegten Regressionsmodellen, Stoffbilanzen "
    "und Betriebsannahmen."
)
