"""Eine Aktie komplett analysieren: Kennzahlen -> Phase und Stärke -> Gates -> Einstieg
-> Risiko -> Szenarien -> Argumente. Ergebnis ist ein JSON-faehiges dict,
das Bericht, Dashboard und Veroeffentlichung gemeinsam nutzen."""

from __future__ import annotations

import math
from datetime import datetime

import pandas as pd

from . import bewertung as bw
from .einstieg import varianten
from .indikatoren import kennzahlen, regime as regime_fn
from .regeln import STANDARD, SYSTEM_KENNZAHLEN
from .risiko import crv
from .szenarien import szenarien


def _sauber(x):
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    if isinstance(x, dict):
        return {k: _sauber(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_sauber(v) for v in x]
    return x


def analysiere(ticker: str, quelle, kapital: float = 10_000.0, regeln=STANDARD,
               benchmark: str | None = "SPY", regime_index: str | None = "SPY",
               regime_sperrt: bool = True, heute: pd.Timestamp | None = None,
               horizont: int = 60) -> dict:
    df = quelle.kurse(ticker)
    stamm = quelle.stammdaten(ticker)
    bench = None
    if benchmark:
        try:
            bench = quelle.kurse(benchmark)["Close"]
        except Exception:
            bench = None
    reg = None
    if regime_index:
        try:
            reg = regime_fn(quelle.kurse(regime_index)["Close"], regeln.regime_ema_kurz, regeln.regime_ema_lang)
            reg["index"] = regime_index
        except Exception:
            reg = None

    fx, fx_text = quelle.fx(stamm.waehrung)
    # Rechnen in der Kurswaehrung: Kapital und Mindest-Order umrechnen
    kapital_lokal = kapital / fx
    regeln_lokal = regeln.mit(min_ordervolumen=regeln.min_ordervolumen / fx)

    k = kennzahlen(df, regeln, bench)
    heute = heute if heute is not None else pd.Timestamp(k["datum"])

    hat_fundament = any(getattr(stamm, f) is not None for f in ("kgv", "kgv_erwartet", "umsatzwachstum", "gewinnmarge"))
    s = bw.saeulen(k, stamm if hat_fundament else None)
    staerke_genau, staerke, fehlend = bw.staerke(s)
    ph = bw.phase(k)

    gs = bw.gates(k, regeln, stamm, reg, heute)
    if not regime_sperrt:
        for g in gs:
            if g.name.startswith("Markt-Regime") and g.status == "nein":
                g.status = "hinweis"
    status, status_text = bw.setup_status(gs)
    signal = status in ("aktiv", "aktiv_pruefen", "gesperrt", "ohne_volumen")

    einst = varianten(k, kapital_lokal, regeln_lokal, signal_heute=signal)
    for e in einst:
        p = e["position"]
        p["einsatz_eur"] = round(p["einsatz"] * fx, 2)
        p["risiko_eur"] = round(p["risiko_eur"] * fx, 2)
        p["hinweise"] = [h.replace(f"{regeln_lokal.min_ordervolumen:,.0f} EUR", f"{regeln.min_ordervolumen:,.0f} EUR")
                         for h in p["hinweise"]]
    haupt = einst[0]
    sz = szenarien(df["Close"], haupt["einstieg"], haupt["stop"], horizont=horizont)
    for key in ("bear", "base", "bull"):
        sz[key]["r"] = round((sz[key]["kurs"] - haupt["einstieg"]) / (haupt["einstieg"] - haupt["stop"]), 2) \
            if sz[key]["kurs"] > haupt["stop"] else -1.0
    sz["crv_bull"] = round(crv(haupt["einstieg"], haupt["stop"], max(sz["bull"]["kurs"], haupt["einstieg"])), 2)

    arg = bw.argumente(k, stamm if hat_fundament else None, reg, SYSTEM_KENNZAHLEN)
    if not hat_fundament:
        arg.contra.insert(0, "Fundamentaldaten in dieser Auswertung nicht enthalten (nur Kursdaten)")

    chart = df.tail(260)
    c = df["Close"]
    sma200 = c.rolling(regeln.sma_lang).mean().tail(260)
    sma50 = c.rolling(50).mean().tail(260)
    s200 = c.rolling(regeln.sma_lang).mean()
    s200_vor = s200.shift(regeln.sma_steigung_tage)
    ph_reihe = [None if pd.isna(a) or pd.isna(b) else
                ((2 if a > b else 1) if x > a else (3 if a > b else 4))
                for x, a, b in zip(c.tail(260), s200.tail(260), s200_vor.tail(260))]

    return _sauber({
        "ticker": ticker,
        "name": stamm.name or ticker,
        "waehrung": stamm.waehrung,
        "datenstand": k["datum"],
        "erstellt": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "quelle": quelle.name,
        "fundament_quelle": stamm.quelle,
        "kapital": kapital,
        "fx": {"eur_je_einheit": fx, "text": fx_text},
        "kennzahlen": k,
        "phase": ph,
        "staerke": staerke,
        "staerke_genau": staerke_genau,
        "saeulen": {n: (round(v * 100, 1) if v is not None else None) for n, v in s.items()},
        "saeulen_text": bw.SAEULEN_TEXT,
        "gewichte": bw.GEWICHTE,
        "nicht_bewertet": fehlend,
        "gates": [g.als_dict() for g in gs],
        "status": status,
        "status_text": status_text,
        "regime": reg,
        "einstieg": einst,
        "szenarien": sz,
        "pro": arg.pro,
        "contra": arg.contra,
        "system": SYSTEM_KENNZAHLEN,
        "regeln": {"stop_atr": regeln.stop_atr, "risiko_je_trade": regeln.risiko_je_trade,
                   "ruin_ceiling": regeln.ruin_ceiling, "min_ordervolumen": regeln.min_ordervolumen,
                   "konzentration": regeln.konzentration, "heat_deckel": regeln.heat_deckel,
                   "stop_atr_min": regeln.stop_atr_min, "max_haltedauer": regeln.max_haltedauer},
        "chart": {
            "datum": [d.strftime("%Y-%m-%d") for d in chart.index],
            "close": [round(float(x), 2) for x in chart["Close"]],
            "volume": [float(x) for x in chart["Volume"]],
            "sma200": [None if pd.isna(x) else round(float(x), 2) for x in sma200],
            "sma50": [None if pd.isna(x) else round(float(x), 2) for x in sma50],
            "phase": ph_reihe,
        },
    })


def rangliste(ticker: list[str], quelle, **kw) -> list[dict]:
    ergebnisse = []
    for t in ticker:
        try:
            ergebnisse.append(analysiere(t, quelle, **kw))
        except Exception as ex:  # ein kaputter Wert stoppt nicht den ganzen Lauf
            ergebnisse.append({"ticker": t, "fehler": str(ex)})
    reihenfolge = {"aktiv": 0, "aktiv_pruefen": 1, "gesperrt": 2, "ohne_volumen": 3, "beobachten": 4, "kein_setup": 5}
    return sorted(ergebnisse, key=lambda e: (reihenfolge.get(e.get("status"), 9), -(e.get("staerke_genau") or 0)))
