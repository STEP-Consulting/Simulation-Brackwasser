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

from html import escape
import hmac
import importlib
import os

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import simulation as sim


def lade_darstellung():
    """Lädt darstellung.py sicher und gibt (modul, fehlertext) zurück."""
    try:
        mod = importlib.import_module("darstellung")
        mod = importlib.reload(mod)
        if not hasattr(mod, "build_svg"):
            return None, "In 'darstellung.py' fehlt die Funktion 'build_svg'."
        return mod, None
    except Exception as exc:
        return None, f"'darstellung.py' konnte nicht geladen werden: {exc}"


dar, dar_import_fehler = lade_darstellung()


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
        margin-bottom: 18px;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
    }

    .page-header-main {
        max-width: 780px;
    }

    .page-header h1 {
        margin: 0;
        color: #174D63;
        font-size: 2rem;
        line-height: 1.15;
    }

    .page-header p {
        color: #617985;
        margin: 7px 0 0 0;
        font-size: 0.98rem;
    }

    .page-header-badges {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }

    .header-badge {
        background: #FFFFFF;
        border: 1px solid #D3E4EB;
        color: #174D63;
        border-radius: 999px;
        padding: 6px 12px;
        font-size: 0.84rem;
        font-weight: 600;
        white-space: nowrap;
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
# 2. HILFSFUNKTIONEN, SVG-FALLBACK & CACHING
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
        submitted = st.form_submit_button("Anmelden", use_container_width=True)

    if submitted:
        if hmac.compare_digest(pwd.encode("utf-8"), soll.encode("utf-8")):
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


def _safe_float(value, default=0.0):
    """Wandelt einen Wert sicher in float um."""
    if value is None:
        return default
    try:
        val = float(value)
        return val if np.isfinite(val) else default
    except (TypeError, ValueError):
        return default


def build_svg_fallback(res):
    """Eingebauter SVG-Generator für das Prozessfließbild als Fallback."""
    p = res.get("parameter") if isinstance(res.get("parameter"), dict) else {}
    df_roh = res.get("df")
    if not isinstance(df_roh, pd.DataFrame) or df_roh.empty or "Strom" not in df_roh.columns:
        raise ValueError("Bilanz-DataFrame ('df') mit Spalte 'Strom' fehlt.")

    d = df_roh.drop_duplicates(subset=["Strom"], keep="first").set_index("Strom")
    k = res.get("kenn") if isinstance(res.get("kenn"), dict) else {}

    nf = bool(p.get("nf", False))
    fcdi = bool(p.get("fcdi", False))
    anteil_prod_pct = _safe_float(p.get("nf_perm_produkt_anteil", 0.0), 0.0)

    def row_name(prefix):
        matches = [n for n in d.index if str(n).startswith(prefix)]
        if not matches:
            raise KeyError(f"Kein Strom mit Präfix '{prefix}' gefunden.")
        return matches[0]

    def has_row(prefix):
        return any(str(n).startswith(prefix) for n in d.index)

    def lab(stream_key):
        r = d.loc[stream_key]
        vol = fmt_de(r.get("Volumenstrom (m³/h)"), 1)
        tds = fmt_de(r.get("TDS (mg/L)"), 0)
        return f"{vol} m³/h · {tds} mg/L"

    W, H = 1220, 345
    Y_PROD = 46
    Y_MAIN = 132
    Y_SOLE = 218
    Y_RECIRC = 280

    BOX_W, BOX_H = 116, 76
    BOX_Y = Y_MAIN - BOX_H / 2

    X_FEED_START = 18
    X_MIX = 165
    X_UO = 215
    X_SINK = 965
    X_ARROW_END = X_SINK - 6

    parts = []

    def add_text(x, y, text, cls="label", anchor="middle"):
        parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}">{escape(str(text))}</text>'
        )

    def ortho_path(pts, radius=8, arrow=True, cls="pipe", marker="url(#arrow)"):
        if len(pts) < 2:
            return
        cmds = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
        for i in range(1, len(pts) - 1):
            x0, y0 = pts[i - 1]
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            dx1, dy1 = x1 - x0, y1 - y0
            dx2, dy2 = x2 - x1, y2 - y1
            len1 = (dx1 * dx1 + dy1 * dy1) ** 0.5
            len2 = (dx2 * dx2 + dy2 * dy2) ** 0.5
            if len1 == 0 or len2 == 0:
                continue
            r = min(radius, len1 / 2, len2 / 2)
            px_in = x1 - (dx1 / len1) * r
            py_in = y1 - (dy1 / len1) * r
            px_out = x1 + (dx2 / len2) * r
            py_out = y1 + (dy2 / len2) * r
            cmds.append(f"L {px_in:.1f} {py_in:.1f}")
            cmds.append(f"Q {x1:.1f} {y1:.1f} {px_out:.1f} {py_out:.1f}")
        cmds.append(f"L {pts[-1][0]:.1f} {pts[-1][1]:.1f}")
        marker_attr = f' marker-end="{marker}"' if arrow else ""
        parts.append(f'<path d="{" ".join(cmds)}" class="{cls}"{marker_attr}/>')

    def draw_unit(x, title, subtitle=None):
        parts.append(
            f'<rect x="{x:.1f}" y="{BOX_Y:.1f}" width="{BOX_W}" height="{BOX_H}" rx="7" class="unit"/>'
        )
        if subtitle:
            add_text(x + BOX_W / 2, BOX_Y + BOX_H / 2 - 2, title, "unit-title")
            add_text(x + BOX_W / 2, BOX_Y + BOX_H / 2 + 15, subtitle, "unit-sub")
        else:
            add_text(x + BOX_W / 2, BOX_Y + BOX_H / 2 + 5, title, "unit-title")

    def draw_sink(y_center, h, title, val_text, cls="sink"):
        y_top = y_center - h / 2
        sink_w = 235
        parts.append(
            f'<rect x="{X_SINK}" y="{y_top:.1f}" width="{sink_w}" height="{h}" rx="7" class="{cls}"/>'
        )
        add_text(X_SINK + sink_w / 2, y_top + 18, title, "sink-title")
        add_text(X_SINK + sink_w / 2, y_top + 35, val_text, "small")

    def draw_node(x, y):
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="node"/>')

    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="100%" viewBox="0 0 {W} {H}" '
        f'preserveAspectRatio="xMidYMid meet" role="img">'
        "<defs>"
        '<marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto" markerUnits="userSpaceOnUse">'
        '<path d="M0,0.8 L7.5,4 L0,7.2 Z" class="head"/>'
        "</marker>"
        '<marker id="arrow-recirc" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto" markerUnits="userSpaceOnUse">'
        '<path d="M0,0.8 L7.5,4 L0,7.2 Z" class="head-recirc"/>'
        "</marker>"
        "</defs>"
        "<style>"
        "text{font-family:Arial,Helvetica,sans-serif;fill:#000000}"
        ".label{font-size:12.5px;font-weight:600;fill:#000000}"
        ".small{font-size:11px;fill:#222222}"
        ".unit-title{font-size:15px;font-weight:700;fill:#000000}"
        ".unit-sub{font-size:10.5px;fill:#333333}"
        ".sink-title{font-size:13px;font-weight:700;fill:#000000}"
        ".kpi{font-size:12px;font-weight:600;fill:#000000}"
        ".unit{fill:#ffffff;stroke:#000000;stroke-width:1.8}"
        ".sink{fill:#ffffff;stroke:#000000;stroke-width:1.8}"
        ".pipe{fill:none;stroke:#000000;stroke-width:1.8}"
        ".pipe-recirc{fill:none;stroke:#333333;stroke-width:1.6;stroke-dasharray:5,3}"
        ".head{fill:#000000}"
        ".head-recirc{fill:#333333}"
        ".node{fill:#000000}"
        "</style>"
    )

    add_text(X_FEED_START, Y_MAIN - 16, "Rohwasser", "label", "start")
    add_text(X_FEED_START, Y_MAIN + 2, f"{fmt_de(p.get('v_feed'), 1)} m³/h", "small", "start")
    add_text(X_FEED_START, Y_MAIN + 16, f"{fmt_de(p.get('tds_feed'), 0)} mg/L TDS", "small", "start")

    ortho_path([(118, Y_MAIN), (X_MIX, Y_MAIN)], arrow=False)
    draw_node(X_MIX, Y_MAIN)
    ortho_path([(X_MIX, Y_MAIN), (X_UO, Y_MAIN)])

    draw_unit(X_UO, "UO", "Umkehrosmose")
    s_uo_in = row_name("2")
    s_uo_perm = row_name("3")
    s_uo_conc = row_name("4")

    add_text(X_UO + BOX_W / 2, BOX_Y - 10, f"Zulauf {lab(s_uo_in)}", "small")

    x_uo_out = X_UO + BOX_W
    ortho_path(
        [(x_uo_out, BOX_Y + 18), (x_uo_out + 26, BOX_Y + 18), (x_uo_out + 26, Y_PROD), (X_ARROW_END, Y_PROD)],
        cls="pipe",
        marker="url(#arrow)",
    )
    add_text(x_uo_out + 36, Y_PROD - 8, f"UO-Permeat: {lab(s_uo_perm)}", "small", "start")

    cur_x = x_uo_out + 75
    ortho_path([(x_uo_out, BOX_Y + 56), (cur_x, BOX_Y + 56)])
    add_text((x_uo_out + cur_x) / 2, BOX_Y + 95, f"{lab(s_uo_conc)}", "small")

    if nf:
        x_nf = cur_x
        draw_unit(x_nf, "NF", "Nanofiltration")
        s_nf_feed_key = row_name("5a") if has_row("5a") else row_name("5")
        s_nf_prod_key = row_name("5b") if has_row("5b") else None
        s_nf_conc = row_name("6")

        x_nf_mid = x_nf + BOX_W / 2
        v_nf_feed = _safe_float(d.loc[s_nf_feed_key, "Volumenstrom (m³/h)"], 0.0)

        if v_nf_feed > 0.001:
            ortho_path(
                [(x_nf_mid, BOX_Y + BOX_H), (x_nf_mid, Y_RECIRC), (X_MIX, Y_RECIRC), (X_MIX, Y_MAIN + 5)],
                cls="pipe-recirc",
                marker="url(#arrow-recirc)",
            )
            add_text(
                (x_nf_mid + X_MIX) / 2,
                Y_RECIRC - 7,
                f"NF-Permeat (Rückführung): {lab(s_nf_feed_key)}",
                "small",
            )

        if anteil_prod_pct > 1.0 and s_nf_prod_key is not None:
            v_nf_prod = _safe_float(d.loc[s_nf_prod_key, "Volumenstrom (m³/h)"], 0.0)
            if v_nf_prod > 0.001:
                x_blend = x_nf + BOX_W + 18
                ortho_path(
                    [(x_nf_mid, BOX_Y + BOX_H), (x_nf_mid, Y_RECIRC - 26), (x
