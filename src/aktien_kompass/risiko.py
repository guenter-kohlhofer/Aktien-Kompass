"""Risiko-Rechner: Positionsgroesse, Stop, Chance-Risiko-Verhaeltnis (CRV),
Konzentration, Mindest-Ordervolumen, KO-Abstand und Gesamtrisiko (Heat).

Grundidee (risikobasiertes Sizing): Nicht "wie viel Geld setze ich ein?",
sondern "wie viel darf ich verlieren, wenn der Stop greift?". Daraus folgt
die Stueckzahl:   Stueck = Risikobudget / (Einstieg - Stop)
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field


@dataclass
class Position:
    stueck: int
    einstieg: float
    stop: float
    einsatz: float
    risiko_eur: float
    risiko_pct: float
    risiko_je_stueck: float
    stop_atr: float | None
    begrenzt_durch: str
    hinweise: list[str] = field(default_factory=list)
    handelbar: bool = True

    def als_dict(self):
        return asdict(self)


def stop_vorschlag(einstieg: float, atr14: float, regeln) -> float:
    """Mechanischer Stop: Einstieg - 2,0 x ATR14 (Regelwerk)."""
    return einstieg - regeln.stop_atr * atr14


def positionsgroesse(kapital: float, einstieg: float, stop: float, regeln, atr14: float | None = None,
                     vola30: float | None = None, risiko_pct: float | None = None,
                     drawdown: float = 0.0) -> Position:
    """Stueckzahl nach Risikobudget, danach alle Deckel. Gibt immer ein
    Ergebnis zurueck; ``handelbar=False`` heisst: nach Regelwerk nicht handeln."""
    if einstieg <= 0 or kapital <= 0:
        raise ValueError("Einstieg und Kapital muessen positiv sein")
    if stop >= einstieg:
        raise ValueError("Stop muss unter dem Einstieg liegen (Long-Position)")

    hinweise: list[str] = []
    r_pct = regeln.risiko_je_trade if risiko_pct is None else risiko_pct
    if r_pct > regeln.ruin_ceiling:
        hinweise.append(f"Risiko {r_pct * 100:.1f} % über dem Ruin-Deckel - auf {regeln.ruin_ceiling * 100:.0f} % begrenzt")
        r_pct = regeln.ruin_ceiling
    if drawdown <= -regeln.drawdown_bremse:
        r_pct /= 2
        hinweise.append(f"Depot {drawdown * 100:.0f} % unter dem Hoch: Drawdown-Bremse, Risiko halbiert")

    abstand = einstieg - stop
    stop_atr = abstand / atr14 if atr14 else None
    if stop_atr is not None and stop_atr < regeln.stop_atr_min - 1e-9:
        hinweise.append(f"Stop nur {stop_atr:.2f} x ATR entfernt - unter der Mindestgrenze "
                        f"{regeln.stop_atr_min} x ATR (Tagesrauschen)")

    budget = kapital * r_pct
    stueck = math.floor(budget / abstand)
    begrenzt = "Risikobudget"

    deckel = regeln.konzentration
    if vola30 is not None and not math.isnan(vola30) and vola30 > regeln.hochvola_schwelle:
        deckel = regeln.konzentration_hochvola
    max_stueck = math.floor(kapital * deckel / einstieg)
    if stueck > max_stueck:
        stueck = max_stueck
        begrenzt = f"Konzentrations-Deckel {deckel * 100:.0f} %"
        hinweise.append(f"Positionsgröße auf {deckel * 100:.0f} % des Kapitals gedeckelt")

    einsatz = stueck * einstieg
    handelbar = stueck > 0
    if stueck == 0:
        hinweise.append("Nicht einmal ein Stück passt ins Risikobudget")
    if einsatz < regeln.min_ordervolumen:
        handelbar = False
        hinweise.append(f"Ordervolumen {einsatz:,.0f} unter {regeln.min_ordervolumen:,.0f} EUR: "
                        "Gebühren fressen die Erwartung - Regel: nicht kleiner handeln, sondern gar nicht")
    if stop_atr is not None and stop_atr < regeln.stop_atr_min - 1e-9:
        handelbar = False

    risiko = stueck * abstand
    return Position(stueck, round(einstieg, 4), round(stop, 4), round(einsatz, 2), round(risiko, 2),
                    round(risiko / kapital, 5), round(abstand, 4),
                    round(stop_atr, 2) if stop_atr is not None else None, begrenzt, hinweise, handelbar)


def crv(einstieg: float, stop: float, ziel: float) -> float:
    """Chance-Risiko-Verhältnis: möglicher Gewinn je 1 Euro Risiko."""
    if einstieg <= stop:
        raise ValueError("Stop muss unter dem Einstieg liegen")
    return (ziel - einstieg) / (einstieg - stop)


def r_vielfaches(einstieg: float, stop: float, kurs: float) -> float:
    """Wie viele R (= geplante Verluste) bringt ein Kurs? -1 = Stop getroffen."""
    return (kurs - einstieg) / (einstieg - stop)


def tranche2_stueck(kapital: float, regeln, risiko_stufe1_eur: float, kauf2: float, stop: float) -> int:
    """Zweite Tranche gegen das RESTBUDGET (nicht verdoppeln): beide Tranchen
    tragen denselben Stop, die zweite wird meist hoeher gekauft."""
    rest = kapital * regeln.risiko_je_trade - risiko_stufe1_eur
    if rest <= 0 or kauf2 <= stop:
        return 0
    return math.floor(rest / (kauf2 - stop))


def ko_check(kurs_stop: float, ko_schwelle: float, atr14: float, regeln) -> dict:
    """Hebelprodukte: die KO-Schwelle (bei Minis die Stop-Loss-Schwelle, nicht
    der Basispreis) muss mindestens 6 x ATR14 unter dem eigenen Stop liegen.
    Ein Knock-out ist kein Stop: er beendet das Papier mit Restwert nahe null."""
    abstand = (kurs_stop - ko_schwelle) / atr14
    return {"abstand_atr": round(abstand, 2), "ok": abstand >= regeln.ko_abstand_atr,
            "max_ko": round(kurs_stop - regeln.ko_abstand_atr * atr14, 4)}


def heat(kapital: float, offene_risiken_eur: list[float], neu_eur: float, regeln) -> dict:
    """Gesamtrisiko aller offenen Positionen (Stop im Gewinn = 0) plus neue Position."""
    alt = sum(max(0.0, r) for r in offene_risiken_eur)
    gesamt = alt + neu_eur
    return {"heat_vorher": round(alt / kapital, 4), "heat_nachher": round(gesamt / kapital, 4),
            "ok": gesamt / kapital <= regeln.heat_deckel + 1e-9}
