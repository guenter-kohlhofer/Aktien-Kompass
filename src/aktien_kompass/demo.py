"""Demo-Datenquelle: Kurs-Schnappschuss im Repo (Datenstand 02.10.2026).

Nur Kursdaten (OHLCV, ursprünglich über yfinance geladen). Keine
Fundamentaldaten, keine Termine - diese Felder bleiben bewusst leer.
Wechselkurse sind feste ANNAHMEN, damit die Demo offline rechnet.
"""

from __future__ import annotations

import os

from .daten import CsvQuelle, Stammdaten

ORDNER = os.path.join(os.path.dirname(__file__), "..", "..", "demo", "daten")

WERTE = {
    # Ticker: (Name, Kurswaehrung)
    "NVDA": ("NVIDIA", "USD"),
    "ASML": ("ASML Holding (ADR)", "USD"),
    "MSFT": ("Microsoft", "USD"),
    "LLY": ("Eli Lilly", "USD"),
    "CAT": ("Caterpillar", "USD"),
    "JPM": ("JPMorgan Chase", "USD"),
    "KO": ("Coca-Cola", "USD"),
    "NKE": ("Nike", "USD"),
    "HO.PA": ("Thales", "EUR"),
    "ABN.AS": ("ABN AMRO", "EUR"),
    "PCO.WA": ("Pepco Group", "PLN"),
    "SPY": ("S&P 500 ETF (Markt-Vergleich)", "USD"),
}

FX_ANNAHME = {"USD": 0.85, "PLN": 0.235}   # EUR je Einheit - Demo-Annahme, nicht live


def demo_quelle(ordner: str | None = None) -> CsvQuelle:
    stamm = {t: Stammdaten(name=n, waehrung=w, quelle="Demo: keine Fundamentaldaten")
             for t, (n, w) in WERTE.items()}
    q = CsvQuelle(os.path.abspath(ordner or ORDNER), stamm, fx=FX_ANNAHME)
    q.name = "Demo-Schnappschuss 02.10.2026 (yfinance-Tageskurse, offline)"
    return q
