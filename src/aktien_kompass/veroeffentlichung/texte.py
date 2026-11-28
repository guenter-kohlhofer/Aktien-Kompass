"""Beitragstexte für Facebook, Instagram, X und LinkedIn.

Stilregeln (aus der bestehenden Kanal-Praxis):
* starker Hook am Anfang, nie eine Definition als Einstieg
* reiner Text ohne Markdown, Hervorhebung per Unicode-Fett, Emojis erwünscht
* Marken-"Wir", Leser per "du", kein "ich"
* Fakten getrennt von Einschätzung, Quellen als kurze Zeile am Ende
* keine Kaufaufforderung, keine Stückzahlen, keine WKN, keine eigene Positionsgröße
"""

from __future__ import annotations

from .recht import Offenlegung, offenlegung_block

_FETT = {**{chr(ord("A") + i): chr(0x1D5D4 + i) for i in range(26)},
         **{chr(ord("a") + i): chr(0x1D5EE + i) for i in range(26)},
         **{chr(ord("0") + i): chr(0x1D7EC + i) for i in range(10)}}


def fett(text: str) -> str:
    """Unicode-Fett (Mathematical Sans-Serif Bold). Umlaute bleiben normal -
    dafür gibt es keine fetten Zeichen."""
    return "".join(_FETT.get(c, c) for c in text)


def _de(x: float, stellen: int = 2) -> str:
    return f"{x:,.{stellen}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(x: float, stellen: int = 0, vorzeichen: bool = True) -> str:
    s = f"{x * 100:+.{stellen}f}" if vorzeichen else f"{x * 100:.{stellen}f}"
    return s.replace(".", ",") + " %"


PHASE_EMOJI = {1: "🌱", 2: "📈", 3: "⛰️", 4: "📉"}


def phase_kurz(a: dict) -> str:
    """z. B. '📈 Phase 2 (Aufwärts) · Stärke 7/10'"""
    ph = a["phase"]
    return f"{PHASE_EMOJI[ph['nr']]} Phase {ph['nr']} ({ph['name']}) · Stärke {a['staerke']}/10"


def hooks(a: dict) -> list[str]:
    """Drei Hook-Varianten zur Auswahl, abhängig vom Zustand der Aktie."""
    n, k, st = a["name"], a["kennzahlen"], a["status"]
    out = []
    if st in ("aktiv", "aktiv_pruefen", "gesperrt"):
        out.append(f"📈 {n} schließt über der 15-Tage-Marke – und das Volumen zieht mit. Startsignal oder Falle?")
    elif st == "ohne_volumen":
        out.append(f"⚠️ {n} springt über eine wichtige Marke – aber ohne Volumen. Genau hier scheitern die meisten Ausbrüche.")
    elif st == "beobachten":
        abst = (k["trigger"] / k["kurs"] - 1)
        out.append(f"🎯 {n} steht nur {_pct(abst, 1, False)} unter einer Marke, die wir genau beobachten. Was passiert, wenn sie fällt?")
    else:
        out.append(f"🧊 {n}: {_pct(k['rendite_12m'])} in zwölf Monaten – warum der Trend noch nicht zurück ist.")
    ph = a["phase"]
    out.append(f"🧭 {fett('Phase ' + str(ph['nr']))} von 4, {fett('Stärke ' + str(a['staerke']))} von 10: "
               f"Wo {n} im Trend wirklich steht.")
    out.append(f"🎲 Vier von fünf Ausbruchs-Trades verlieren. Warum {n} trotzdem auf unserem Radar ist.")
    return out


def facebook(a: dict, o: Offenlegung, erstellt: str, hook_index: int = 0) -> str:
    k, sz = a["kennzahlen"], a["szenarien"]
    w = a.get("waehrung") or ""
    linie = "———————————"
    ph = a["phase"]
    linie200 = "steigend ↗️" if k["sma200"] > k["sma200_vor"] else "fallend ↘️"
    rel = k.get("rel_6m")
    rel_txt = f"{_pct(rel)} gegenüber dem S&P 500 (6 Monate)" if rel is not None else f"{_pct(k['rendite_6m'])} in 6 Monaten"
    zeilen = [
        hooks(a)[hook_index],
        "",
        linie,
        f"📊 {fett('DIE ZAHLEN')} (Schluss {a['datenstand_de']})",
        f"• Kurs: {_de(k['kurs'])} {w}",
        f"• 200-Tage-Linie: {_de(k['sma200'])} {w}, {linie200}",
        f"• Relative Stärke: {rel_txt}",
        f"• Abstand zum 52-Wochen-Hoch: {_pct(k['abstand_hoch52'], 1)}",
        f"• Volumen heute: {round(k['vol_quote'] * 100)} % vom Durchschnitt (28 Tage)",
        f"• Schwankung: {round(k['vola30'] * 100)} % pro Jahr (annualisiert)",
        "",
        f"🧭 {fett('DIE PHASE')}: {PHASE_EMOJI[ph['nr']]} {fett(str(ph['nr']))} von 4 – {fett(ph['name'].upper())}",
        "👉 1 Boden · 2 Aufwärts · 3 Gipfel · 4 Abwärts. Gehandelt wird nur Phase 2.",
        f"💪 {fett('STÄRKE')}: {fett(str(a['staerke']))} von 10",
        "👉 Trend, relative Stärke, Volumen und Ruhe des Kursverlaufs – jede Säule offen gerechnet.",
        "",
        f"🎯 {fett('DIE MARKEN')}",
        f"• Ausbruchsmarke (Hoch der letzten 15 Tage): {_de(k['trigger'])} {w}",
        f"• Trend-Grenze (200-Tage-Linie): {_de(k['sma200'])} {w}",
        f"• Typische Tagesbewegung (ATR): {_de(k['atr14'])} {w}",
        "",
        f"🔮 {fett('SZENARIEN')} (ca. 3 Monate, Rechenmodell ohne Richtungsannahme)",
        f"🟢 Bull: über {_de(sz['bull']['kurs'])} {w} – in 1 von 10 simulierten Verläufen",
        "👉 Trend setzt sich fort, neue Hochs mit Volumen.",
        f"🟡 Base: um {_de(sz['base']['kurs'])} {w} – der mittlere Verlauf",
        "👉 Seitwärts, ohne klare Richtung.",
        f"🔴 Bear: unter {_de(sz['bear']['kurs'])} {w} – in 1 von 10 simulierten Verläufen",
        "👉 Ausbruch scheitert oder der Gesamtmarkt dreht.",
        "",
        f"✅ {fett('WAS DAFÜR SPRICHT')}",
        *([f"• {p}" for p in a["pro"][:3]] or ["• aktuell wenig"]),
        "",
        f"⚠️ {fett('WAS DAGEGEN SPRICHT')}",
        *[f"• {c}" for c in a["contra"][:4]],
        "",
        f"📌 {fett('NICHT VERGESSEN')}",
        "Die Szenarien sind keine Kursziele, sondern eine Bandbreite aus der bisherigen Schwankung. "
        "Ein Trendfolge-System verliert die Mehrzahl seiner Einzeltrades – der Ertrag kommt aus wenigen großen Läufen. "
        "Quartalszahlen können jeden Chart über Nacht entwerten.",
        linie,
        offenlegung_block(o, erstellt, a["datenstand_de"]),
        "",
        f"📰 Quellen: Kursdaten {a['quelle_kurz']}; eigene Berechnung (Aktien-Kompass).",
        "",
        "#Aktien #Börse #Trading #Österreich",
    ]
    return "\n".join(zeilen)


def instagram(a: dict, o: Offenlegung, erstellt: str) -> str:
    k, sz = a["kennzahlen"], a["szenarien"]
    w = a.get("waehrung") or ""
    return "\n".join([
        hooks(a)[0],
        "",
        f"🧭 {phase_kurz(a)}",
        f"🎯 Ausbruchsmarke {_de(k['trigger'])} {w} · Trend-Grenze {_de(k['sma200'])} {w}",
        f"🟢 {_de(sz['bull']['kurs'])} · 🟡 {_de(sz['base']['kurs'])} · 🔴 {_de(sz['bear']['kurs'])} {w} (Bandbreite 3 Monate, keine Kursziele)",
        "",
        "Alle Zahlen und Gegenargumente im Beitrag auf Facebook. ➡️",
        "",
        offenlegung_block(o, erstellt, a["datenstand_de"], kurz=True),
        f"Quellen: {a['quelle_kurz']}; eigene Berechnung.",
        "",
        "#aktien #börse #trading #österreich #investieren",
    ])


def x_thread(a: dict, o: Offenlegung, erstellt: str) -> list[str]:
    k, sz = a["kennzahlen"], a["szenarien"]
    w = a.get("waehrung") or ""
    teile = [
        f"{hooks(a)[0]} 🧵",
        f"Phase {a['phase']['nr']} von 4 ({a['phase']['name']}), Stärke {a['staerke']}/10. Kurs {_de(k['kurs'])} {w}, 200-Tage-Linie {_de(k['sma200'])}, "
        f"Ausbruchsmarke {_de(k['trigger'])}. Volumen {round(k['vol_quote'] * 100)} % vom Schnitt.",
        f"Bandbreite 3 Monate (Simulation, keine Richtung unterstellt): 🟢 {_de(sz['bull']['kurs'])} · "
        f"🟡 {_de(sz['base']['kurs'])} · 🔴 {_de(sz['bear']['kurs'])} {w}. Keine Kursziele.",
        "Dagegen: " + "; ".join(a["contra"][:2]),
        offenlegung_block(o, erstellt, a["datenstand_de"], kurz=True)
        + f" Quellen: {a['quelle_kurz']}; eigene Berechnung.",
    ]
    return teile


def linkedin(a: dict, o: Offenlegung, erstellt: str) -> str:
    """Sachlicher Ton, Fokus auf das Werkzeug (Portfolio), nicht auf die Aktie."""
    return "\n".join([
        f"Wie bewertet man eine Aktie, ohne zu raten? Am Beispiel {a['name']}:",
        "",
        "Unser Aktien-Kompass rechnet jede Zahl deterministisch aus Kursdaten – ein Sprachmodell schätzt hier nichts.",
        f"• Trendphase nach Weinstein: {a['name']} steht in Phase {a['phase']['nr']} von 4 ({a['phase']['name']})",
        f"• Stärke {a['staerke']}/10 aus fünf offenen Säulen (Trend, relative Stärke, Volumen, Ruhe, Fundament)",
        "• harte Regeln (Gates) entscheiden, ob ein Setup überhaupt in Frage kommt",
        "• Positionsgröße aus dem Risiko je Trade, nicht aus dem Bauch",
        "• Szenarien per Simulation ohne Richtungsannahme – keine Kursziele",
        "• jeder Beitrag läuft durch eine automatische Prüfung der Offenlegungspflichten (MAR Art. 20)",
        "",
        offenlegung_block(o, erstellt, a["datenstand_de"], kurz=True),
        f"Quellen: {a['quelle_kurz']}; eigene Berechnung.",
        "",
        "#Python #Automatisierung #KI #Finanzmarkt",
    ])
