# Aktien-Kompass

[![tests](https://github.com/guenter-kohlhofer/Aktien-Kompass/actions/workflows/tests.yml/badge.svg)](https://github.com/guenter-kohlhofer/Aktien-Kompass/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Lizenz](https://img.shields.io/badge/Lizenz-MIT-555)

**Regelbasierte Aktienbewertung mit Risiko-Rechner, Einstiegsvarianten, Szenarien und einer
geprüften Veröffentlichungs-Pipeline für Social Media.**

Ein Lauf bewertet eine Watchlist, zeigt für jede Aktie, was das Regelwerk erlaubt und was es
kostet, wenn es schiefgeht, und erzeugt auf Wunsch fertige Beiträge für Facebook, Instagram,
X und LinkedIn. Jeder Beitrag läuft vorher durch eine automatische Prüfung der
EU-Offenlegungspflichten. **Gepostet wird nie automatisch.**

**▶ [Live-Demo des Dashboards](https://guenter-kohlhofer.github.io/Aktien-Kompass/docs/demo/dashboard.html)**
(Demo-Daten bis 02.10.2026, läuft im Browser ohne Installation)

> ⚠️ **Keine Anlageberatung.** Ein privates Lern- und Portfolio-Projekt. Das Werkzeug beschreibt,
> was ein Regelwerk sagt; es empfiehlt nichts und postet nichts. Entscheidungen trifft ein Mensch.

![Dashboard](docs/bilder/dashboard.png)

> **English abstract:** A deterministic stock-rating tool built on a documented swing-trading
> rule set: a Weinstein trend phase (1–4) plus a transparent 0–10 strength rating, hard rule gates, risk-based position sizing, entry
> variants, and bull/base/bear scenarios from a drift-free block bootstrap. A publishing module
> turns an analysis into ready-to-post texts and a graphic and checks them against the EU Market
> Abuse Regulation's disclosure rules for investment recommendations (MAR Art. 20, Delegated
> Regulation 2016/958). Nothing is ever posted automatically. Not investment advice.

---

## Was das Werkzeug macht

| Schritt | Frage | Ergebnis |
|---|---|---|
| **1 · Phase und Stärke** | Wo im Trend steht die Aktie, und wie gut? | Phase 1–4 (Boden, Aufwärts, Gipfel, Abwärts) und Stärke 0–10 |
| **2 · Gates** | Erlaubt das Regelwerk überhaupt einen Einstieg? | ✓ / ✕ / ? je Regel und ein klarer Status |
| **3 · Einstieg** | Wo und wie? | bis zu vier Varianten, als „gemessen" oder „ungemessen" markiert |
| **4 · Risiko** | Wie viel, und was kostet der Fehler? | Stückzahl, Einsatz, Risiko in Euro, CRV, alle Deckel |
| **5 · Szenarien** | Was ist in drei Monaten realistisch? | Bull / Base / Bear als Bandbreite, Stop-Quote |
| **6 · Argumente** | Was spricht dafür, was dagegen? | automatisch erzeugte Pro- und Contra-Liste |
| **7 · Beitrag** | Wie teile ich die Analyse rechtssicher? | Texte für vier Kanäle, Grafik, Prüfprotokoll, Freigabe-Liste |

### Phase: wo im Trend steht die Aktie?

Nach Stan Weinstein durchläuft jede Aktie vier Phasen. Der Aktien-Kompass ordnet sie mit zwei
Fragen zu: Liegt der Kurs über der 200-Tage-Linie? Steigt die Linie (Vergleich mit vor 20 Tagen)?

| | Linie steigt | Linie fällt |
|---|---|---|
| **Kurs darüber** | **2 · Aufwärts** (einzige handelbare Phase) | **1 · Boden** |
| **Kurs darunter** | **3 · Gipfel** | **4 · Abwärts** |

Phase 2 ist exakt die Trendregel des Regelwerks (Stage 2), es gibt keine zweite Definition.
Der Chart zeigt die Phase zusätzlich als farbiges Band für jeden Tag.

### Stärke: fünf Säulen, nichts geschätzt

| Säule | Gewicht | Gemessen an |
|---|---|---|
| Trend | 30 % | Kurs über steigender 200-Tage-Linie (Stage 2 nach Weinstein), 50-Tage-Linie, Steigung |
| Relative Stärke | 25 % | Rendite gegenüber dem Markt (6 und 12 Monate), Abstand zum 52-Wochen-Hoch |
| Volumen | 15 % | Volumen an Plus- gegen Minus-Tage (50 Tage), heutiges Volumen gegen Schnitt |
| Ruhe | 15 % | Schwankung (30 Tage, annualisiert), größter Rückgang im letzten Jahr |
| Fundament | 15 % | KGV, Umsatzwachstum, Gewinnmarge (live über yfinance) |

Fehlt eine Säule (z. B. Fundamentaldaten offline), wird sie **nicht geschätzt**, sondern
herausgenommen und die übrigen Gewichte werden hochgerechnet. Das Dashboard zeigt das an.

Die Stärke wird von 0 bis 10 angegeben. **Sie ist eine Rangliste, kein Kaufsignal.** Ob ein Einstieg in Frage kommt, entscheiden
allein die Gates.

### Gates: die harten Regeln

| Regel | Bedingung |
|---|---|
| Phase 2 | Kurs über der 200-Tage-Linie **und** diese steigt (Stage 2) |
| Auslöser | Tagesschluss über dem Hoch der letzten 15 Handelstage |
| Volumen-Gate | Tagesvolumen ≥ 100 % des 28-Tage-Schnitts (die Regel mit dem am besten belegten Eigenwert) |
| Earnings-Sperre | keine Neueröffnung kurz vor Quartalszahlen; ohne Termin: „offen, prüfen" |
| Markt-Regime | Index EMA10 über EMA20 |

### Risiko: erst der Verlust, dann die Größe

```
Risikobudget = Kapital × 2,5 %          (nie mehr als 5 %, Ruin-Deckel)
Stop         = Einstieg − 2 × ATR14      (mindestens 1,5 × ATR, sonst Tagesrauschen)
Stück        = Risikobudget ÷ (Einstieg − Stop)
```

Danach greifen die Deckel: höchstens 25 % des Kapitals in einem Titel (20 % bei > 100 %
Schwankung), Ordervolumen mindestens 500 € (sonst fressen Gebühren die Erwartung: „nicht
kleiner handeln, sondern gar nicht"), Gesamtrisiko aller Positionen höchstens 15 %, bei −15 %
vom Depot-Hoch halbiert sich das Risiko. Für Hebelprodukte prüft `ko_check`, ob die
Knock-out-Schwelle mindestens 6 × ATR unter dem Stop liegt, denn **ein Knock-out ist kein Stop**.

Alle Zahlen stehen an einer Stelle: [`src/aktien_kompass/regeln.py`](src/aktien_kompass/regeln.py).
Herkunft und Messungen: [docs/METHODIK.md](docs/METHODIK.md).

### Szenarien: Bandbreite statt Prophezeiung

5.000 Kurspfade per Block-Bootstrap aus den Tagesrenditen der letzten zwei Jahre, **mit
herausgerechneter Richtung** (Drift = 0). Bear / Base / Bull sind das 10. / 50. / 90. Perzentil
nach rund drei Monaten. Dazu: wie oft der Stop berührt wird und wie oft +2 R erreicht werden.

Die Stop-Quote liegt typischerweise bei 60–80 %. Das ist kein Fehler, sondern die ehrliche
Wahrheit über Trendfolge: Die meisten Einzeltrades verlieren, der Ertrag kommt aus wenigen
großen Läufen. Ein Test stellt sicher, dass das Modell ohne Richtung keinen Gewinn vortäuscht.

## Veröffentlichung: fertig formuliert, rechtlich geprüft, nie automatisch gepostet

```
python -m aktien_kompass beitrag NVDA --ersteller "Vorname Nachname" --position keine
```

erzeugt einen Ordner `ausgabe/beitraege/JJJJ-MM-TT_NVDA/` mit

- `facebook.txt`: Hook, Zahlen, Phase und Stärke, Marken, Szenarien 🟢🟡🔴, Pro/Contra, Offenlegung, Quellen
- `instagram.txt`, `x.txt` (Thread), `linkedin.txt`
- `hook_varianten.txt`: drei Einstiege zur Auswahl
- `grafik.png`: 1080 × 1350, dunkles Design mit Phasen-Leiste, Stärke und Kursverlauf im Hintergrund
- `FREIGABE.txt`: Ergebnis der automatischen Prüfung und die Punkte, die ein Mensch bestätigen muss

Beispiel: [docs/beispiel_facebook.txt](docs/beispiel_facebook.txt) und
![Beitragsgrafik](docs/bilder/beitragsgrafik.png)

**Die automatische Prüfung stoppt einen Beitrag, wenn**

- Name des Erstellers, Offenlegung der eigenen Position, Datum und Uhrzeit, Datenstand,
  Risikohinweis oder Quellen fehlen,
- Kursmarken nicht als Rechenergebnis mit Annahmen gekennzeichnet sind,
- Aufforderungen oder Versprechen vorkommen („jetzt kaufen", „garantiert", „Kursziel", 🚀 …),
- Partei- oder Mediennamen im Text stehen,
- der Ersteller im Wert innerhalb einer selbst gesetzten Sperrfrist gehandelt hat.

Frühere Analysen zum selben Wert (12 Monate) werden aus einem Protokoll automatisch in die
Offenlegung übernommen. Warum all das nötig ist: [docs/RECHT.md](docs/RECHT.md).

## Schnellstart

```bash
pip install -e ".[live,test]"

python -m aktien_kompass demo                     # offline: Demo-Daten, Dashboard, ein Beitrag
python -m aktien_kompass bewerten NVDA SAP.DE OMV.VI VOE.VI --kapital 8500
python -m aktien_kompass dashboard NVDA ASML MSFT RHM.DE --kapital 8500
python -m aktien_kompass risiko --kapital 8500 --einstieg 120 --stop 112 --atr 4
python -m pytest -q
```

Das Dashboard ist **eine einzige HTML-Datei** ohne Server: Rangliste, Chart mit Ausbruchsmarke,
Stop und Szenario-Fächer, Risiko-Rechner zum Verändern, Einstiegsvarianten, Pro/Contra und die
Beitragsvorschau mit Prüfergebnis.

## Architektur

```mermaid
flowchart LR
    subgraph Daten
        YF[yfinance<br/>Tageskurse, Stammdaten, FX] --> Q
        CSV[CSV-Schnappschuss<br/>offline, Tests] --> Q
        Q[Datenquelle]
    end
    subgraph Rechnen [Deterministisch - Python]
        Q --> K[indikatoren.py]
        K --> S[bewertung.py<br/>Phase, Stärke, Gates]
        K --> E[einstieg.py]
        E --> R[risiko.py]
        K --> SZ[szenarien.py<br/>Block-Bootstrap]
        RG[regeln.py<br/>eine Quelle fuer alle Zahlen] -.-> S & E & R
    end
    S & R & SZ --> A[analyse.py<br/>ein JSON je Aktie]
    A --> D[dashboard.html]
    A --> V[veroeffentlichung<br/>Texte · Grafik · Pruefung]
    V --> F{{Mensch:<br/>prueft, gibt frei, postet}}
```

| Datei | Zweck |
|---|---|
| `daten.py` | Datenquellen (yfinance live, CSV offline), Wechselkurse |
| `indikatoren.py` | SMA, EMA, ATR, Schwankung, Auslöser, Volumen, relative Stärke |
| `bewertung.py` | Phase, Stärke-Säulen, Gates, Status, Pro/Contra |
| `einstieg.py` | Einstiegsvarianten mit Stop und Größe |
| `risiko.py` | Positionsgröße, CRV, Konzentration, KO-Abstand, Heat, zweite Tranche |
| `szenarien.py` | Bull/Base/Bear, Stop-Quote, Fächer für den Chart |
| `analyse.py` | setzt alles zusammen, Rangliste |
| `dashboard.py` + `dashboard_vorlage.html` | interaktives Dashboard als eine Datei |
| `veroeffentlichung/` | `texte.py`, `grafik.py`, `recht.py` (Pflichtangaben), `pruefung.py` |

## Bewusste Grenzen

- **Daten:** yfinance ist kostenlos und ~15 Minuten verzögert, für Tagesschluss-Analysen
  ausreichend, aber keine offizielle Börsenquelle. Wichtige Zahlen vor einer Veröffentlichung
  gegen eine zweite Quelle prüfen.
- **Demo-Daten** enden am 02.10.2026, Wechselkurse sind dort feste Annahmen.
- **Earnings-Termine** liefert yfinance nicht immer; das Gate steht dann auf „offen".
- **Backtest-Kennzahlen** in `regeln.py` stammen aus der Messreihe des zugrunde liegenden
  Regelwerks und haben einen dokumentierten Überlebens-Bias.
- **Keine Rechtsberatung.** `docs/RECHT.md` fasst die Recherche zusammen; im Zweifel FMA oder
  eine Anwältin bzw. einen Anwalt fragen.

## Disclaimer

Privates Lern- und Portfolio-Projekt. **Keine Anlageberatung, keine Handelsempfehlung.**
Aktien können stark fallen, Hebelprodukte können zum Totalverlust führen. Jede Entscheidung
liegt bei der handelnden Person.

## Autor

Günter Kohlhofer, Graz. IT-Techniker mit rund zehn Jahren Praxis, Schwerpunkt
KI-gestützte Automatisierung. Regeln, Ziele, Grenzen und Prüfung stammen von mir; den Code
hat Claude geschrieben (Vibe Coding). Alle Zahlen rechnet ausschließlich Python, kein Sprachmodell.
Verwandtes Projekt:
[ai-trading-workbench](https://github.com/guenter-kohlhofer/ai-trading-workbench).

MIT-Lizenz, siehe [LICENSE](LICENSE).
