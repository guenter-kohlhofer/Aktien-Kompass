"""Automatische Prüfung eines Beitrags VOR der Veröffentlichung.

Ergebnis: Liste von Befunden mit Stufe "stopp" (darf so nicht raus) oder
"hinweis" (bitte ansehen). Das Werkzeug postet nie selbst - es prüft und
legt die Texte zur Freigabe ab.
"""

from __future__ import annotations

import re
from datetime import date

# Formulierungen, die eine Aufforderung, ein Versprechen oder Übertreibung sind.
VERBOTEN = [
    r"\bjetzt kaufen\b", r"\bkauf(t|en)? jetzt\b", r"\beinsteigen\b", r"\bnachkaufen\b",
    r"\bgarantiert\b", r"\bsicher(e|er)? gewinn", r"\bkann nicht verlieren\b", r"\brisikolos\b",
    r"\bverdoppeln\b", r"\bverdreifachen\b", r"\bto the moon\b", r"🚀", r"\bkursziel\b",
    r"\bkaufempfehlung\b", r"\bverkaufsempfehlung\b", r"\bstrong buy\b", r"\bmuss man haben\b",
]

# Keine Partei- oder Mediennamen (Kanal-Regel). Unternehmen sind erlaubt.
# Die Quellenzeile am Ende ist ausgenommen.
NAMEN = ["ÖVP", "SPÖ", "FPÖ", "NEOS", "KPÖ", "Grünen", "ORF", "Krone", "Kronen Zeitung", "Kurier",
         "Der Standard", "Die Presse", "oe24", "Kleine Zeitung", "Puls 24", "ServusTV", "Bild-Zeitung",
         "Spiegel", "Handelsblatt", "CDU", "SPD", "AfD"]

PFLICHT = {
    "ersteller": (r"Ersteller:", "Identität des Erstellers fehlt (VO 2016/958 Art. 2)"),
    "position": (r"(KEINE Position|Interessenkonflikt)", "Offenlegung eigener Positionen fehlt (Art. 5)"),
    "zeit": (r"\d{2}\.\d{2}\.\d{4}, \d{2}:\d{2} (MEZ|MESZ)", "Datum und Uhrzeit fehlen (Art. 3 Abs. 1 lit. e, Art. 7)"),
    "datenstand": (r"Stand|Kursdaten", "Datenstand der Kurse fehlt (Art. 4 Abs. 1 lit. g)"),
    "risiko": (r"(Totalverlust|keine Anlageberatung|Keine Anlageberatung)", "Risikohinweis fehlt"),
    "quellen": (r"Quellen?:", "Quellenzeile fehlt (Art. 3 Abs. 1 lit. b)"),
}


def pruefen(text: str, kanal: str = "facebook", eigene_trades: list[dict] | None = None,
            ticker: str | None = None, heute: date | None = None, sperrfrist: int = 3,
            szenarien_im_text: bool = True) -> list[dict]:
    befunde: list[dict] = []
    koerper = text.split("Quellen:")[0] if "Quellen:" in text else text
    klein = koerper.lower()

    for muster in VERBOTEN:
        if re.search(muster, klein):
            befunde.append({"stufe": "stopp", "regel": "Formulierung",
                            "text": f"Unzulässige Formulierung gefunden: '{muster}' (Aufforderung/Versprechen)"})
    for name in NAMEN:
        if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", koerper):
            befunde.append({"stufe": "stopp", "regel": "Namen",
                            "text": f"Partei- oder Medienname '{name}' im Text - bitte abstrahieren"})
    for key, (muster, meldung) in PFLICHT.items():
        if not re.search(muster, text):
            befunde.append({"stufe": "stopp", "regel": f"Pflichtangabe:{key}", "text": meldung})
    if szenarien_im_text and not re.search(r"(keine Kursziele|Rechenmodell|Bandbreite)", text):
        befunde.append({"stufe": "stopp", "regel": "Prognose",
                        "text": "Kursmarken ohne Kennzeichnung als Rechenergebnis/Annahmen (Art. 3 Abs. 1 lit. d)"})

    # Selbst gesetzte Schutzregel gegen "Scalping": kein eigener Handel im Wert
    # rund um den Beitrag. Gesetzlich ist keine feste Frist vorgeschrieben.
    if eigene_trades and ticker:
        heute = heute or date.today()
        for t in eigene_trades:
            if t.get("ticker") == ticker:
                d = t["datum"] if isinstance(t["datum"], date) else date.fromisoformat(t["datum"])
                if abs((heute - d).days) <= sperrfrist:
                    befunde.append({"stufe": "stopp", "regel": "Sperrfrist",
                                    "text": f"Eigener Trade in {ticker} am {d:%d.%m.%Y} - innerhalb der "
                                            f"Sperrfrist von {sperrfrist} Tagen um den Beitrag"})

    if kanal == "x":
        for i, teil in enumerate(text.split("\n\n---\n\n"), 1):
            if len(teil) > 280:
                befunde.append({"stufe": "hinweis", "regel": "Länge",
                                "text": f"X-Teil {i} hat {len(teil)} Zeichen (> 280)"})
    if text.lstrip().lower().startswith(("was ist", "definition", "unter einer")):
        befunde.append({"stufe": "hinweis", "regel": "Hook", "text": "Beitrag beginnt mit einer Definition statt einem Hook"})
    return befunde


def freigabe(befunde: list[dict]) -> bool:
    return not any(b["stufe"] == "stopp" for b in befunde)
