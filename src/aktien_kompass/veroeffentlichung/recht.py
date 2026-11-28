"""Pflichtangaben fuer veroeffentlichte Aktienanalysen (EU/Oesterreich).

KEINE RECHTSBERATUNG. Zusammenfassung der Rechtslage nach eigener Recherche
(Stand 28.11.2026), Quellen in docs/RECHT.md:

* Marktmissbrauchsverordnung (EU) Nr. 596/2014 (MAR), Art. 3 Abs. 1 Nr. 34/35:
  Eine Anlageempfehlung ist sehr weit gefasst - jede oeffentliche Information,
  die eine Anlagestrategie zu einem Wertpapier ausdruecklich oder implizit
  empfiehlt oder nahelegt, einschliesslich jeder Meinung zum kuenftigen Kurs.
  Ein Facebook-Beitrag mit Szenarien und Kursmarken faellt darunter.
* MAR Art. 20 + Delegierte Verordnung (EU) 2016/958:
  Art. 2 Identitaet des Erstellers, Art. 3 objektive Darstellung (Fakten von
  Meinung trennen, Quellen, Prognosen kennzeichnen + Annahmen, Datum/Uhrzeit),
  Art. 5 Offenlegung von Interessen und Interessenkonflikten (eigene Position!),
  Art. 7 Datum und Uhrzeit der ersten Verbreitung.
  Fuer "Experten" (wer wiederholt Anlageentscheidungen vorschlaegt und sich als
  erfahren praesentiert - ESMA, 06.02.2024) zusaetzlich Art. 4 (Methode,
  Zeithorizont, Risikohinweis, Aktualisierung, Liste frueherer Empfehlungen
  zum selben Wert in 12 Monaten) und Art. 6 (Netto-Position > 0,5 %).
* ESMA: Offenlegung gehoert IN den Beitrag, je Kanal; ein Link allein reicht
  moeglicherweise nicht. Disclaimer schuetzen nicht vor der Einstufung als
  Anlageberatung, wenn Empfehlungen persoenlich zugeschnitten sind (FMA).
* Marktmanipulation (MAR Art. 12/15): irrefuehrende Signale, verschwiegene
  Interessenkonflikte als Indiz; Strafen fuer natuerliche Personen bis
  5 Mio. EUR (Manipulation) bzw. 500.000 EUR (Empfehlungs-Pflichten).

Das Werkzeug geht deshalb vom strengeren Fall "Experte" aus.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Offenlegung:
    """Angaben des Erstellers. Werden in JEDEN Beitrag geschrieben."""

    ersteller: str = "Max Mustermann"          # Art. 2: Name der natuerlichen Person
    rolle: str = "privater Marktbeobachter, kein Finanzdienstleister"
    kanal: str = "Trading Radar Austria"
    position: str = "keine"   # "keine" | "long" | "short" | "long (Hebelprodukt)" ...
    weitere_konflikte: str = "keine"           # Bezahlung, Kooperation, Affiliate ...
    methodik_link: str = "github.com/<benutzer>/aktien-kompass#methodik"
    aktualisierung: str = "keine regelmäßige Aktualisierung geplant"
    sperrfrist_tage: int = 3   # selbst gesetzt: kein eigener Handel im Wert +-3 Tage um den Beitrag
    fruehere: list[str] = field(default_factory=list)  # wird aus dem Protokoll befuellt


def zeitstempel(dt: datetime | None = None) -> str:
    """Datum/Uhrzeit für Art. 3/7. Wiener Zeit; MEZ/MESZ je nach Datum."""
    dt = dt or datetime.now()
    try:
        from zoneinfo import ZoneInfo
        dt = dt.astimezone(ZoneInfo("Europe/Vienna")) if dt.tzinfo else dt.replace(tzinfo=ZoneInfo("Europe/Vienna"))
        zone = "MESZ" if dt.dst() and dt.dst().total_seconds() else "MEZ"
    except Exception:  # pragma: no cover - ohne Zeitzonen-Datenbank
        zone = "MEZ"
    return dt.strftime("%d.%m.%Y, %H:%M ") + zone


def offenlegung_block(o: Offenlegung, erstellt: str, datenstand: str, kurz: bool = False) -> str:
    pos = ("Der Ersteller hält KEINE Position in diesem Wert."
           if o.position.strip().lower() == "keine"
           else f"⚠️ Interessenkonflikt: Der Ersteller hält eine Position ({o.position}) in diesem Wert.")
    fr = "; ".join(o.fruehere) if o.fruehere else "keine"
    if kurz:
        return (f"Ersteller: {o.ersteller} ({o.rolle}) · {pos} · Erstellt {erstellt}, "
                f"Kurse Stand {datenstand} · Keine Anlageberatung, Totalverlust möglich.")
    return "\n".join([
        f"ℹ️ Ersteller: {o.ersteller}, {o.rolle} ({o.kanal}).",
        f"🔎 {pos} Sonstige Interessenkonflikte: {o.weitere_konflikte}.",
        f"🕒 Erstellt und erstmals veröffentlicht: {erstellt}. Kursdaten: Schluss vom {datenstand}.",
        "📐 Methode: regelbasierte Trend-Analyse (200-Tage-Linie, 15-Tage-Hoch, Volumen) und "
        "Simulation der Schwankung ohne Richtungsannahme; Kursmarken sind Rechenergebnisse, keine Kursziele. "
        f"Details: {o.methodik_link}",
        f"⏳ Zeithorizont: ca. 3 Monate. Aktualisierung: {o.aktualisierung}. "
        f"Frühere Analysen zu diesem Wert (12 Monate): {fr}.",
        "⚠️ Persönliche Markteinschätzung, keine Anlageberatung und keine Aufforderung zum Kauf oder "
        "Verkauf. Aktien schwanken stark, Hebelprodukte können zum Totalverlust führen. "
        "Vergangene Entwicklungen sind kein verlässlicher Indikator für die Zukunft.",
    ])
