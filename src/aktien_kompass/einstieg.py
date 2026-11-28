"""Einstiegsmoeglichkeiten. Jede Variante mit Einstieg, Stop, Stueckzahl und
dem ehrlichen Vermerk, ob sie zum gemessenen Regelwerk gehoert."""

from __future__ import annotations

from .risiko import positionsgroesse, stop_vorschlag


def varianten(k: dict, kapital: float, regeln, signal_heute: bool) -> list[dict]:
    a = k["atr14"]
    out = []

    def bau(key, titel, einstieg, groesse_faktor, regelwerk, wann, text):
        stop = stop_vorschlag(einstieg, a, regeln)
        pos = positionsgroesse(kapital, einstieg, stop, regeln, atr14=a, vola30=k["vola30"],
                               risiko_pct=regeln.risiko_je_trade * groesse_faktor)
        out.append({"key": key, "titel": titel, "einstieg": round(einstieg, 2), "stop": round(stop, 2),
                    "regelwerk": regelwerk, "wann": wann, "text": text, "position": pos.als_dict()})

    # A) Kern-Regel: Tagesschluss ueber der Marke + Volumen >= 100 %
    marke = k["trigger"]
    bau("schluss", "Ausbruch per Tagesschluss", max(k["kurs"], marke) if signal_heute else marke, 1.0,
        "gemessen", "Schluss über der 15-Tage-Marke UND Volumen >= 100 % (nach US-Schluss geprüft)",
        "Die Kernregel. Wartet auf die Bestätigung am Tagesende - weniger Fehlausbrüche, "
        "dafür etwas höherer Einstieg.")

    # B) Stufe 1 intraday: Stop-Buy bei Marke + 0,5 x ATR, halbe Groesse
    bau("stufe1", "Stufe 1: Stop-Buy intraday (halbe Größe)", marke + regeln.stufe1_k_atr * a, 0.5,
        "gemessen", f"Kauforder liegt bei Marke + {regeln.stufe1_k_atr} x ATR im Markt",
        "Früher dabei, aber nur halbe Größe. Die zweite Hälfte erst bei bestätigtem Schluss - "
        "gerechnet gegen das Restbudget, nicht verdoppelt.")

    # C) Folgetag ohne liegende Order: Marke ohne den Signaltag
    if signal_heute:
        bau("alt", "Folgetag: Marke ohne Signaltag", k["trigger_alt"], 1.0, "gemessen",
            "Signal gestern, keine Order im Markt: heute gilt das 15-Tage-Hoch ohne den Signaltag",
            "Füllt in der Messung deutlich häufiger als das Hoch des Signaltags.")

    # D) Ruecksetzer zur 20-Tage-Linie - NICHT Teil der gemessenen Regeln
    if k["kurs"] > k["ema20"]:
        bau("ruecksetzer", "Rücksetzer zur 20-Tage-Linie", k["ema20"], 1.0, "ungemessen",
            "Limit-Order an der EMA20, nur solange der Trend intakt ist",
            "Besserer Preis, aber: kommt oft nicht, und wenn, dann manchmal als Beginn einer Schwäche. "
            "Im Regelwerk nicht gemessen - nur als Information.")
    return out
