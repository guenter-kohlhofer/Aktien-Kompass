"""Bewertung nach dem Phasen-Modell, die Regel-Pruefungen (Gates) und
automatisch erzeugte Pro- und Gegenargumente.

Wichtig fuer das Verstaendnis:
* Die **Phase** (1 Boden, 2 Aufwaerts, 3 Gipfel, 4 Abwaerts) sagt, in welchem
  Abschnitt ihres Trends eine Aktie steht (nach Stan Weinstein, vereinfacht auf
  die 200-Tage-Linie). Nur Phase 2 ist nach dem Regelwerk handelbar.
* Die **Staerke** (0 bis 10) sagt, wie gut die Aktie innerhalb ihrer Phase
  dasteht. Sie wird aus fuenf offen gerechneten Saeulen gebildet und ist eine
  Rangliste, kein Kaufsignal.
* Die **Gates** sind die harten Regeln des Regelwerks. Nur sie entscheiden,
  ob ueberhaupt ein Einstieg in Frage kommt. Hohe Staerke ersetzt kein Gate.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import pandas as pd

from .indikatoren import clip01

GEWICHTE = {"trend": 30, "staerke": 25, "volumen": 15, "ruhe": 15, "fundament": 15}

SAEULEN_TEXT = {
    "trend": "Trend (Kurs über steigender 200-Tage-Linie, 50-Tage-Linie, Steigung)",
    "staerke": "Relative Stärke (gegenüber dem Markt, Nähe zum Jahreshoch)",
    "volumen": "Volumen (kauft oder verkauft das große Geld?)",
    "ruhe": "Ruhe (Schwankung und groesster Rückgang im letzten Jahr)",
    "fundament": "Fundament (Bewertung, Wachstum, Marge)",
}


def _lin(x, schlecht, gut) -> float:
    """Lineare Skala: Wert bei 'schlecht' = 0, bei 'gut' = 1, dazwischen linear."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return float("nan")
    return clip01((x - schlecht) / (gut - schlecht))


def _mittel(teile: list[tuple[float, float]]) -> float | None:
    """Gewichtetes Mittel, fehlende Werte (nan) fallen heraus. None = nichts da."""
    gut = [(w, v) for w, v in teile if not (isinstance(v, float) and math.isnan(v))]
    if not gut:
        return None
    return sum(w * v for w, v in gut) / sum(w for w, _ in gut)


def saeulen(k: dict, stamm) -> dict:
    stage2 = k["kurs"] > k["sma200"] and k["sma200"] > k["sma200_vor"]
    steigung = k["sma200"] / k["sma200_vor"] - 1
    trend = (0.5 if stage2 else 0.0) \
        + (0.2 if k["kurs"] > k["sma50"] else 0.0) \
        + (0.15 if k["sma50"] > k["sma200"] else 0.0) \
        + 0.15 * clip01(steigung / 0.03)

    rel6 = k["rel_6m"] if k["rel_6m"] is not None else k["rendite_6m"]
    rel12 = k["rel_12m"] if k["rel_12m"] is not None else k["rendite_12m"]
    staerke = _mittel([(0.4, _lin(rel6, -0.20, 0.20)),
                       (0.2, _lin(rel12, -0.30, 0.30)),
                       (0.4, _lin(k["abstand_hoch52"], -0.30, 0.0))])

    volumen = _mittel([(0.6, _lin(k["auf_ab_volumen"], 0.7, 1.5)),
                       (0.4, _lin(k["vol_quote"], 0.5, 1.5))])

    ruhe = _mittel([(0.5, _lin(k["vola30"], 0.80, 0.15)),
                    (0.5, _lin(k["max_dd_1j"], -0.50, -0.10))])

    fundament = None
    if stamm is not None:
        kgv = stamm.kgv_erwartet if stamm.kgv_erwartet else stamm.kgv
        fundament = _mittel([
            (0.35, _lin(kgv, 60, 15) if kgv and kgv > 0 else float("nan")),
            (0.35, _lin(stamm.umsatzwachstum, -0.05, 0.25)),
            (0.30, _lin(stamm.gewinnmarge, 0.0, 0.25)),
        ])
    return {"trend": trend, "staerke": staerke, "volumen": volumen, "ruhe": ruhe, "fundament": fundament}


PHASEN = {
    1: ("Boden", "Kurs über der 200-Tage-Linie, die Linie fällt aber noch: "
                 "der Abwärtstrend läuft aus, ein neuer Aufwärtstrend ist nicht bestätigt"),
    2: ("Aufwärts", "Kurs über der steigenden 200-Tage-Linie: intakter Aufwärtstrend, "
                    "die einzige handelbare Phase im Regelwerk"),
    3: ("Gipfel", "Kurs unter der 200-Tage-Linie, die Linie steigt aber noch: "
                  "der Aufwärtstrend bricht, eine Abwärtsphase ist nicht bestätigt"),
    4: ("Abwärts", "Kurs unter der fallenden 200-Tage-Linie: intakter Abwärtstrend"),
}


def phase(k: dict) -> dict:
    """Trendphase nach Weinstein, vereinfacht auf zwei Fragen:
    Liegt der Kurs ueber der 200-Tage-Linie? Steigt die Linie (20 Tage)?

                     Linie steigt     Linie faellt
    Kurs darueber    2 Aufwaerts      1 Boden
    Kurs darunter    3 Gipfel         4 Abwaerts

    Phase 2 ist exakt das Trend-Gate des Regelwerks (Stage 2, keine zweite Definition)."""
    ueber = k["kurs"] > k["sma200"]
    steigt = k["sma200"] > k["sma200_vor"]
    nr = (2 if steigt else 1) if ueber else (3 if steigt else 4)
    name, text = PHASEN[nr]
    return {"nr": nr, "name": name, "text": text,
            "steigung_200": round((k["sma200"] / k["sma200_vor"] - 1) * 100, 2),
            "abstand_200": round((k["kurs"] / k["sma200"] - 1) * 100, 1)}


def staerke(s: dict) -> tuple[float, int, list[str]]:
    """Staerke 0-10 aus den fuenf Saeulen. Saeulen ohne Daten werden nicht
    geschaetzt, sondern herausgenommen; die uebrigen Gewichte werden hochgerechnet.
    Rueckgabe: (genauer Wert 0-10 fuer die Sortierung, gerundeter Wert, fehlende Saeulen)."""
    teile = [(GEWICHTE[n], v) for n, v in s.items() if v is not None]
    fehlend = [n for n, v in s.items() if v is None]
    genau = sum(w * v for w, v in teile) / sum(w for w, _ in teile) * 10
    return round(genau, 2), int(round(genau)), fehlend


@dataclass
class Gate:
    name: str
    status: str          # "ok", "nein", "offen"
    detail: str

    def als_dict(self):
        return {"name": self.name, "status": self.status, "detail": self.detail}


def _de(x: float, n: int = 2) -> str:
    return f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def gates(k: dict, regeln, stamm, regime: dict | None, heute: pd.Timestamp) -> list[Gate]:
    g = []
    ph = phase(k)
    g.append(Gate("Phase 2 (Aufwärts, Stage 2)", "ok" if ph["nr"] == 2 else "nein",
                  f"Kurs {_de(k['kurs'], 2)} {'>' if k['kurs'] > k['sma200'] else '<'} SMA200 {_de(k['sma200'], 2)}, "
                  f"SMA200 {'steigend' if k['sma200'] > k['sma200_vor'] else 'fallend'} → Phase {ph['nr']} ({ph['name']})"))

    ueber = k["kurs"] > k["trigger"]
    g.append(Gate("Auslöser (Schluss über 15-Tage-Hoch)", "ok" if ueber else "nein",
                  f"Schluss {_de(k['kurs'], 2)} vs. Marke {_de(k['trigger'], 2)}"
                  + ("" if ueber else f" (fehlen {_de((k['trigger'] - k['kurs']) / k['atr14'], 1)} x ATR)")))

    vq = k["vol_quote"]
    g.append(Gate("Volumen-Gate (>= 100 % vom 28-Tage-Schnitt)",
                  "offen" if math.isnan(vq) else ("ok" if vq >= regeln.vol_gate else "nein"),
                  "kein Volumen" if math.isnan(vq) else f"{vq * 100:.0f} %"))

    if stamm is not None and stamm.naechste_zahlen is not None:
        tage = (stamm.naechste_zahlen.normalize() - heute.normalize()).days
        if 0 <= tage <= regeln.earnings_sperre_tage:
            g.append(Gate("Earnings-Sperre", "nein", f"Zahlen in {tage} Tagen ({stamm.naechste_zahlen:%d.%m.%Y})"))
        else:
            g.append(Gate("Earnings-Sperre", "ok", f"nächste Zahlen {stamm.naechste_zahlen:%d.%m.%Y}"))
    else:
        g.append(Gate("Earnings-Sperre", "offen",
                      "Termin unbekannt - vor jedem Einstieg auf der Investor-Relations-Seite prüfen"))

    if regime is None:
        g.append(Gate("Markt-Regime (Gate 0)", "offen", "kein Index geladen"))
    else:
        g.append(Gate("Markt-Regime (Gate 0)", "ok" if regime["gruen"] else "nein",
                      f"{regime.get('index', 'Index')}: EMA10 {_de(regime['ema_kurz'], 1)} "
                      f"{'>' if regime['gruen'] else '<'} EMA20 {_de(regime['ema_lang'], 1)}"))
    return g


def setup_status(gs: list[Gate]) -> tuple[str, str]:
    """Verdichtet die Gates zu einem Status. Bewusst keine Worte wie
    'kaufen' oder 'verkaufen': das Werkzeug beschreibt, der Mensch entscheidet."""
    s = {x.name.split(" (")[0]: x.status for x in gs}
    if s.get("Phase 2") != "ok":
        return "kein_setup", "Kein Setup: nicht in Phase 2 (Aufwärts)"
    if s.get("Auslöser") != "ok":
        return "beobachten", "Beobachten: Trend intakt, Auslöser noch nicht erreicht"
    if s.get("Volumen-Gate") != "ok":
        return "ohne_volumen", "Auslöser ohne Volumenbestätigung: nach Regelwerk kein Einstieg"
    blocker = [n for n, st in s.items() if st == "nein"]
    if blocker:
        return "gesperrt", "Auslöser aktiv, aber gesperrt durch: " + ", ".join(blocker)
    offen = [n for n, st in s.items() if st == "offen"]
    if offen:
        return "aktiv_pruefen", "Auslöser aktiv - offen zu prüfen: " + ", ".join(offen)
    return "aktiv", "Auslöser aktiv, alle Regeln erfüllt"


@dataclass
class Argumente:
    pro: list[str] = field(default_factory=list)
    contra: list[str] = field(default_factory=list)


def argumente(k: dict, stamm, regime, sys_kz: dict) -> Argumente:
    a = Argumente()
    if k["kurs"] > k["sma200"] and k["sma200"] > k["sma200_vor"]:
        a.pro.append("Intakter Aufwärtstrend: Kurs über der steigenden 200-Tage-Linie")
    else:
        a.contra.append("Kein intakter Aufwärtstrend (Kurs unter oder 200-Tage-Linie fallend)")
    if k["rel_6m"] is not None:
        if k["rel_6m"] > 0.05:
            a.pro.append(f"Stärker als der Markt: {k['rel_6m'] * 100:+.0f} Prozentpunkte in 6 Monaten")
        elif k["rel_6m"] < 0:
            a.contra.append(f"Schwächer als der Markt: {k['rel_6m'] * 100:+.0f} Prozentpunkte in 6 Monaten")
    if k["abstand_hoch52"] > -0.05:
        a.pro.append("Notiert nahe am 52-Wochen-Hoch (wenig Verkäufer über dem Kurs)")
    elif k["abstand_hoch52"] < -0.25:
        a.contra.append(f"{k['abstand_hoch52'] * 100:.0f} % unter dem 52-Wochen-Hoch")
    if not math.isnan(k["auf_ab_volumen"]):
        if k["auf_ab_volumen"] > 1.2:
            a.pro.append(f"Volumen an Plus-Tagen {k['auf_ab_volumen']:.1f}-mal so hoch wie an Minus-Tagen")
        elif k["auf_ab_volumen"] < 0.9:
            a.contra.append("Mehr Volumen an Minus-Tagen als an Plus-Tagen (Abgabedruck)")
    if k["vola30"] > 0.60:
        a.contra.append(f"Hohe Schwankung: {k['vola30'] * 100:.0f} % p. a. - Stop und Positionsgröße entsprechend")
    if k["abstand_sma50_atr"] > 7:
        a.contra.append(f"Überhitzt: {k['abstand_sma50_atr']:.1f} x ATR über der 50-Tage-Linie "
                        "(Rückschläge werden wahrscheinlicher)")
    if regime is not None and not regime["gruen"]:
        a.contra.append("Markt-Regime rot: der Gesamtmarkt ist kurzfristig im Abwärtsimpuls")
    if stamm is not None:
        kgv = stamm.kgv_erwartet or stamm.kgv
        if kgv and kgv > 40:
            a.contra.append(f"Hohe Bewertung: KGV {kgv:.0f} - Enttäuschungen werden teuer")
        if stamm.umsatzwachstum and stamm.umsatzwachstum > 0.15:
            a.pro.append(f"Umsatzwachstum {stamm.umsatzwachstum * 100:.0f} % zum Vorjahr")
        if stamm.naechste_zahlen is None:
            a.contra.append("Termin der nächsten Quartalszahlen nicht geprüft (Kurssprung-Risiko)")
    a.contra.append(f"Grundrate des Systems: rund {sys_kz['trefferquote'] * 100:.0f} % Treffer - "
                    "die meisten Einzeltrades enden am Stop; der Gewinn kommt aus wenigen großen Läufen")
    return a
