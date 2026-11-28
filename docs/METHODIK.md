# Methodik

Der Aktien-Kompass übernimmt die Regeln eines schriftlich geführten Swing-Trading-Regelwerks
(Fassung Herbst 2026). Dessen Grundsatz: **Eine Regel, die eine Zahl trägt, wird gemessen oder
gestrichen.** „Klingt plausibel" reicht nicht.

## Woher die Zahlen kommen

Die Messungen stammen aus einer eigenen Backtest-Reihe: 156 bis 199 US- und europäische Aktien,
Tageskurse über yfinance, Zeitfenster 2016–2023 und 2023–2026 getrennt (in-sample /
out-of-sample), Kosten und 27,5 % KESt eingerechnet. Ergebnisse in R (1 R = der geplante Verlust
eines Trades).

| Regel | Wert | Befund |
|---|---|---|
| Volumen-Gate | ≥ 100 % des 28-Tage-Schnitts | einzige Auswahlregel mit eigenständig belegtem Nutzen: +0,061 R je Trade, Intervall über null (1.709 Trades) |
| Stop | Einstieg − 2,0 × ATR14 | Optimum der getesteten Abstände: Ø +0,073 R statt +0,061 R bei 1,75 × ATR, Trefferquote 40 → 44 % |
| Stage 2 (Phase 2) | Kurs über steigender 200-Tage-Linie | ersetzt EMA-Stapel und RSL27: beide filterten fast nichts (RSL27: 3 von 1.524 Signalen) und kosteten Durchsatz; ohne sie +14 % Trades und +10 % Erwartungswert |
| Chase-Grenze | gestrichen | eine Grenze für „zu weit gelaufen" kostete 24 % der Trades und 70 % des Erwartungswerts |
| Halten | bis Stop oder 250 Handelstage, kein Zielkurs | in 30 dokumentierten Ausstiegen gab es null Zielkurs-Ausstiege; ohne Trail 2,55 statt 1,40 R je Kapital-Slot und Jahr (2023–26) bzw. 1,90 statt 1,19 (2016–23) |
| Risiko je Trade | 2,5 % | unter einem Viertel-Kelly von ~4 %, Ruin-Deckel 5 % |
| Mindest-Order | 500 € | darunter frisst die Ordergebühr einen großen Teil der Erwartung; in der eigenen Praxis verursachten Kleinorders den Großteil der Gebühren |

## Der Preis, offen benannt

- **Trefferquote rund 21 %.** Vier von fünf Trades verlieren, die mittlere Verlustserie liegt bei
  knapp sechs. Wer das nicht aushält, hält die Regeln nicht durch.
- **Erwartungswert im Backtest +0,15 R netto je Trade.** Das ist eine kleine Kante; sie wirkt nur
  mit vielen Trades und konsequenter Ausführung.
- **Überlebens-Bias:** Das Aktien-Universum sind die Indexmitglieder von heute. Das beschönigt,
  vor allem bei langer Haltedauer.
- **Der Auslöser selbst** (15-Tage-Hoch) hat in der Messung keinen eigenen Vorteil gegenüber
  einem beliebigen Tag; der Vorteil entsteht aus Trendfilter, Volumen und Ausstiegsregel zusammen.

## Was das Werkzeug zusätzlich macht (ungemessen, als Information markiert)

- **Phase 1, 3 und 4:** beschreibende Einordnung nach Weinstein (Kurs zur 200-Tage-Linie × Richtung
  der Linie). Gemessen ist nur Phase 2 als Trendregel; die übrigen Phasen sind Information.
- **Stärke 0–10:** eine Rangliste zum schnellen Vergleich. Gewichte sind gesetzt, nicht optimiert.
- **Einstieg am Rücksetzer zur 20-Tage-Linie:** im Dashboard als „ungemessen" gekennzeichnet.
- **Szenarien:** reine Schwankungs-Simulation ohne Richtung. Sie beschreiben, was die bisherige
  Schwankung zulässt, nicht was passieren wird.
