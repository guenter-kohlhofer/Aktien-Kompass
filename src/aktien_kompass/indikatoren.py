"""Technische Kennzahlen. Reine Funktionen auf pandas-Serien, ohne Netz.

Ein Sprachmodell schaetzt hier nichts: jede Zahl kommt aus den Kursdaten.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


def sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n).mean()


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    """Average True Range (einfacher Durchschnitt der True Range, wie im Regelwerk)."""
    vor = df["Close"].shift(1)
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - vor).abs(), (df["Low"] - vor).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()


def vola_annualisiert(close: pd.Series, n: int = 30) -> float:
    r = close.pct_change().dropna().tail(n)
    return float(r.std() * math.sqrt(252)) if len(r) >= n else float("nan")


def rendite(close: pd.Series, tage: int) -> float:
    if len(close) <= tage:
        return float("nan")
    return float(close.iloc[-1] / close.iloc[-1 - tage] - 1)


def max_drawdown(close: pd.Series, tage: int = 252) -> float:
    c = close.tail(tage)
    return float((c / c.cummax() - 1).min())


def kennzahlen(df: pd.DataFrame, regeln, benchmark: pd.Series | None = None) -> dict:
    """Alle Kennzahlen für den letzten Handelstag eines Kursverlaufs."""
    if len(df) < regeln.sma_lang + regeln.sma_steigung_tage:
        raise ValueError(f"Zu wenig Historie: {len(df)} Tage, noetig {regeln.sma_lang + regeln.sma_steigung_tage}")
    c, h, v = df["Close"], df["High"], df["Volume"]
    kurs = float(c.iloc[-1])
    s200 = sma(c, regeln.sma_lang)
    s50 = sma(c, 50)
    atr14 = atr(df, regeln.atr_tage)
    a = float(atr14.iloc[-1])

    # Ausloeser: Hoch der 15 Handelstage VOR heute (heute zaehlt nicht mit)
    trigger = float(h.iloc[-1 - regeln.trigger_tage:-1].max())
    # Variante "ALT": Marke ohne den Signaltag (fuer den Folgetag nach einem Signal)
    trigger_alt = float(h.iloc[-regeln.trigger_tage:].max())

    vol_schnitt = v.iloc[-1 - regeln.vol_tage:-1].mean()
    vol_quote = float(v.iloc[-1] / vol_schnitt) if vol_schnitt and vol_schnitt > 0 else float("nan")

    hoch52 = float(h.tail(252).max())

    # Auf-/Ab-Volumen der letzten 50 Tage: kauft das grosse Geld oder verkauft es?
    tail = df.tail(50)
    auf = tail.loc[tail["Close"] > tail["Close"].shift(1), "Volume"].sum()
    ab = tail.loc[tail["Close"] < tail["Close"].shift(1), "Volume"].sum()
    auf_ab = float(auf / ab) if ab > 0 else float("nan")

    rel = {}
    if benchmark is not None and len(benchmark) > 130:
        b = benchmark.reindex(c.index).ffill()
        for name, t in (("3m", 63), ("6m", 126), ("12m", 252)):
            rel[name] = rendite(c, t) - rendite(b, t)

    return {
        "datum": c.index[-1].strftime("%Y-%m-%d"),
        "kurs": kurs,
        "sma200": float(s200.iloc[-1]),
        "sma200_vor": float(s200.iloc[-1 - regeln.sma_steigung_tage]),
        "sma50": float(s50.iloc[-1]),
        "ema20": float(ema(c, 20).iloc[-1]),
        "atr14": a,
        "atr_pct": a / kurs,
        "vola30": vola_annualisiert(c, 30),
        "trigger": trigger,
        "trigger_alt": trigger_alt,
        "vol_quote": vol_quote,
        "hoch52": hoch52,
        "abstand_hoch52": kurs / hoch52 - 1,
        "abstand_sma50_atr": (kurs - float(s50.iloc[-1])) / a if a else float("nan"),
        "rendite_3m": rendite(c, 63),
        "rendite_6m": rendite(c, 126),
        "rendite_12m": rendite(c, 252),
        "rel_3m": rel.get("3m"),
        "rel_6m": rel.get("6m"),
        "rel_12m": rel.get("12m"),
        "max_dd_1j": max_drawdown(c, 252),
        "auf_ab_volumen": auf_ab,
    }


def regime(index_close: pd.Series, kurz: int = 10, lang: int = 20) -> dict:
    """Gate 0: Index EMA10 über EMA20 = Markt erlaubt neue Swing-Einstiege."""
    e1, e2 = ema(index_close, kurz).iloc[-1], ema(index_close, lang).iloc[-1]
    return {"gruen": bool(e1 > e2), "ema_kurz": float(e1), "ema_lang": float(e2),
            "datum": index_close.index[-1].strftime("%Y-%m-%d")}


def clip01(x: float) -> float:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return 0.0
    return max(0.0, min(1.0, float(x)))
