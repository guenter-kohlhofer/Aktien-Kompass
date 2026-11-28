"""Veröffentlichung: Texte, Grafik, Pflichtangaben und Prüfung.

``paket()`` erzeugt einen Ordner mit allen Kanal-Texten, der Grafik, dem
Prüfprotokoll und einer Freigabe-Checkliste. Es wird NICHTS gepostet:
Veröffentlichen ist immer ein bewusster, manueller Schritt.
"""

from __future__ import annotations

import json
import os
from datetime import date, datetime

from .grafik import grafik
from .pruefung import freigabe, pruefen
from .recht import Offenlegung, zeitstempel
from .texte import facebook, hooks, instagram, linkedin, x_thread

PROTOKOLL = "veroeffentlichungen.jsonl"


def _quelle_kurz(a: dict) -> str:
    q = a.get("quelle", "")
    if "yfinance" in q.lower() or "yahoo" in q.lower():
        return "Yahoo Finance (verzögert)"
    return q


def fruehere(protokoll: str, ticker: str, heute: date) -> list[str]:
    """Art. 4 Abs. 1 lit. i: frühere Analysen zum selben Wert (12 Monate)."""
    if not os.path.exists(protokoll):
        return []
    out = []
    with open(protokoll, encoding="utf-8") as f:
        for z in f:
            e = json.loads(z)
            d = date.fromisoformat(e["datum"])
            if e["ticker"] == ticker and 0 <= (heute - d).days <= 365:
                out.append(f"{d:%d.%m.%Y} (Phase {e['phase']}, Stärke {e['staerke']}, {e['status']})")
    return out


def paket(a: dict, ziel: str, o: Offenlegung | None = None, eigene_trades: list[dict] | None = None,
          protokoll: str | None = None, jetzt: datetime | None = None, hook_index: int = 0,
          foto: str | None = None) -> dict:
    o = o or Offenlegung()
    jetzt = jetzt or datetime.now()
    protokoll = protokoll or os.path.join(ziel, "..", PROTOKOLL)
    o.fruehere = fruehere(protokoll, a["ticker"], jetzt.date())
    a = dict(a)
    a["datenstand_de"] = datetime.strptime(a["datenstand"], "%Y-%m-%d").strftime("%d.%m.%Y")
    a["quelle_kurz"] = _quelle_kurz(a)
    erstellt = zeitstempel(jetzt)

    ordner = os.path.join(ziel, f"{jetzt:%Y-%m-%d}_{a['ticker'].replace('.', '-')}")
    os.makedirs(ordner, exist_ok=True)
    texte = {
        "facebook": facebook(a, o, erstellt, hook_index),
        "instagram": instagram(a, o, erstellt),
        "x": "\n\n---\n\n".join(x_thread(a, o, erstellt)),
        "linkedin": linkedin(a, o, erstellt),
    }
    ergebnis = {"ordner": ordner, "dateien": [], "pruefung": {}, "hooks": hooks(a)}
    for kanal, text in texte.items():
        pfad = os.path.join(ordner, f"{kanal}.txt")
        with open(pfad, "w", encoding="utf-8") as f:
            f.write(text)
        ergebnis["dateien"].append(pfad)
        bef = pruefen(text, kanal, eigene_trades, a["ticker"], jetzt.date(), o.sperrfrist_tage,
                      szenarien_im_text=kanal != "linkedin")
        ergebnis["pruefung"][kanal] = {"freigabe": freigabe(bef), "befunde": bef}

    with open(os.path.join(ordner, "hook_varianten.txt"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(f"Variante {i + 1}:\n{h}" for i, h in enumerate(ergebnis["hooks"])))
    ergebnis["dateien"].append(grafik(a, os.path.join(ordner, "grafik.png"), o.kanal, foto))

    alle_ok = all(p["freigabe"] for p in ergebnis["pruefung"].values())
    zeilen = [f"FREIGABE-CHECKLISTE {a['name']} ({a['ticker']}) - erstellt {erstellt}", "",
              "Automatische Prüfung: " + ("BESTANDEN" if alle_ok else "NICHT BESTANDEN - siehe unten"), ""]
    for kanal, p in ergebnis["pruefung"].items():
        zeilen.append(f"[{'OK' if p['freigabe'] else 'STOPP'}] {kanal}")
        zeilen += [f"    - {b['stufe'].upper()}: {b['text']}" for b in p["befunde"]]
    zeilen += ["", "Vor dem Posten von Hand bestätigen:",
               "[ ] Am selben Tag posten - sonst neu erzeugen (Zeitstempel = erste Veröffentlichung, Art. 7)",
               "[ ] Position im Wert stimmt (Offenlegung: '" + o.position + "')",
               f"[ ] Kein eigener Trade in {a['ticker']} von {o.sperrfrist_tage} Tagen vor bis {o.sperrfrist_tage} Tage nach dem Beitrag",
               "[ ] Termin der nächsten Quartalszahlen geprüft (Investor-Relations-Seite)",
               "[ ] Zahlen gegen eine zweite Quelle geprüft (Kurs, 52-Wochen-Hoch)",
               "[ ] Kein Partei- oder Medienname im Text, Quellenzeile vollständig",
               "[ ] Beitrag passt zur allgemeinen Marktlage, nicht zu einem eigenen Hebel-Setup"]
    with open(os.path.join(ordner, "FREIGABE.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(zeilen))
    ergebnis["freigabe"] = alle_ok
    with open(os.path.join(ordner, "analyse.json"), "w", encoding="utf-8") as f:
        json.dump(a, f, ensure_ascii=False, indent=1)
    return ergebnis


def protokollieren(a: dict, protokoll: str, jetzt: datetime | None = None) -> None:
    """Nach dem tatsächlichen Posten aufrufen: hält die Veröffentlichung fest
    (Grundlage für 'frühere Analysen' in künftigen Beiträgen)."""
    jetzt = jetzt or datetime.now()
    with open(protokoll, "a", encoding="utf-8") as f:
        f.write(json.dumps({"datum": jetzt.date().isoformat(), "zeit": jetzt.strftime("%H:%M"),
                            "ticker": a["ticker"], "phase": a["phase"]["nr"], "staerke": a["staerke"],
                            "status": a["status"]},
                           ensure_ascii=False) + "\n")


__all__ = ["paket", "protokollieren", "Offenlegung", "pruefen", "freigabe"]
