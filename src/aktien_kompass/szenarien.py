"""Szenarien Bull / Base / Bear - als statistische Bandbreite, nicht als Prognose.

Methode (offen gelegt, damit jeder sie pruefen kann):
1. Aus den Tagesrenditen der letzten zwei Jahre wird der Durchschnitt
   herausgerechnet (Drift = 0). Wir unterstellen also bewusst KEINE Richtung.
2. 5.000 Kurspfade werden durch zufaelliges Ziehen von 5-Tage-Bloecken aus
   diesen Renditen simuliert (Block-Bootstrap: echte Schwankungsmuster,
   inklusive Ausreisser, statt Normalverteilung).
3. Bear / Base / Bull = 10. / 50. / 90. Perzentil des Kurses am Horizont.
4. Zusaetzlich: Anteil der Pfade, die zwischendurch den Stop beruehren.
   Alle Pfade starten beim geplanten Einstieg (nicht beim heutigen Kurs):
   die Frage ist "was passiert, nachdem ich eingestiegen bin?".

Warum die Stop-Quote hoch ist: Bei 2 x ATR Abstand und ~3 Monaten Horizont
beruehrt ein richtungsloser Kurs den Stop in grob 60-80 % der Faelle. Das
deckt sich mit der Trefferquote des Systems (~21 %): Ein Trendfolge-System
verdient nicht an der Trefferquote, sondern an den wenigen großen Laeufen.

Grenzen: Vergangene Schwankung ist kein Versprechen fuer die Zukunft.
Kursluecken (z. B. nach Quartalszahlen) koennen groesser sein als je zuvor.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .risiko import r_vielfaches


def simulieren(close: pd.Series, horizont: int = 60, pfade: int = 5000, block: int = 5,
               seed: int = 42, start: float | None = None) -> np.ndarray:
    r = np.log(close / close.shift(1)).dropna().tail(504).to_numpy()
    if len(r) < 60:
        raise ValueError("Zu wenig Historie für Szenarien")
    # Drift heraus: keine Richtung unterstellt. Der Abzug von var/2 macht den
    # erwarteten KURS (nicht nur den Log-Kurs) konstant - sonst entstuende
    # durch die Konvexitaet eine kuenstliche Aufwaertsneigung.
    r = r - r.mean() - r.var() / 2
    rng = np.random.default_rng(seed)
    bloecke = int(np.ceil(horizont / block))
    starts = rng.integers(0, len(r) - block, size=(pfade, bloecke))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(pfade, -1)[:, :horizont]
    s0 = float(close.iloc[-1]) if start is None else float(start)
    return s0 * np.exp(np.cumsum(r[idx], axis=1))


def szenarien(close: pd.Series, einstieg: float, stop: float, horizont: int = 60, seed: int = 42) -> dict:
    # Pfade starten beim geplanten Einstieg: 'Was passiert, NACHDEM ich drin bin?'
    pfade = simulieren(close, horizont=horizont, seed=seed, start=einstieg)
    ende = pfade[:, -1]
    tief = pfade.min(axis=1)
    p_stop = float((tief <= stop).mean())
    p10, p50, p90 = np.percentile(ende, [10, 50, 90])
    hoch = float(np.percentile(pfade.max(axis=1), 75))
    # Ergebnis je Pfad nach der Regel: am ersten Tag unter dem Stop raus - zum
    # Kurs DIESES Tages (Luecken eingeschlossen, daher oft etwas schlechter als -1 R),
    # sonst Stand am Horizont.
    unter = pfade <= stop
    getroffen = unter.any(axis=1)
    erster = unter.argmax(axis=1)
    ausstieg = np.where(getroffen, pfade[np.arange(len(pfade)), erster], ende)
    r_pfad = (ausstieg - einstieg) / (einstieg - stop)

    def eintrag(name, kurs, text):
        return {"name": name, "kurs": round(float(kurs), 2),
                "veraenderung": round(float(kurs / einstieg - 1), 4),
                "r": round(r_vielfaches(einstieg, stop, max(float(kurs), stop)), 2),
                "beschreibung": text}

    return {
        "horizont_tage": horizont,
        "methode": "Block-Bootstrap der Tagesrenditen der letzten 2 Jahre, Drift = 0, 5.000 Pfade",
        "p_stop": round(p_stop, 3),
        "p_ueber_2r": round(float((r_pfad >= 2).mean()), 3),
        "r_mittel_ohne_richtung": round(float(r_pfad.mean()), 2),
        "bear": eintrag("Bear", p10, "Rückschlag: Ausbruch scheitert oder Markt dreht; "
                        "fällt der Kurs unter den Stop, endet der Trade mit -1 R."),
        "base": eintrag("Base", p50, "Seitwärts: der Kurs pendelt ohne klare Richtung um den Einstieg; der Trade läuft weiter (kein Zielkurs)."),
        "bull": eintrag("Bull", p90, "Trend setzt sich fort: neue Hochs, Volumen bestätigt."),
        "hoch_75": round(hoch, 2),
        "annahmen": [
            "Keine Richtung unterstellt (Drift = 0): Bull und Bear sind gleich wahrscheinlich.",
            f"Schwankung wie in den letzten 2 Jahren; Horizont {horizont} Handelstage (~3 Monate).",
            f"Startpunkt ist der geplante Einstieg {einstieg:.2f}, nicht der heutige Kurs.",
            "Kurslücken über den Stop hinweg sind möglich; dann ist der Verlust größer als 1 R.",
            "Das Regelwerk hat keinen Zielkurs: Ausstieg am Stop oder nach 250 Handelstagen.",
        ],
        "faecher": {
            "p10": [round(float(x), 2) for x in np.percentile(pfade, 10, axis=0)[::5]],
            "p50": [round(float(x), 2) for x in np.percentile(pfade, 50, axis=0)[::5]],
            "p90": [round(float(x), 2) for x in np.percentile(pfade, 90, axis=0)[::5]],
        },
    }
