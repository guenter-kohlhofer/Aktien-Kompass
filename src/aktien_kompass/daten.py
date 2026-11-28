"""Datenquellen. Zwei Wege, eine Form.

* ``YahooQuelle``  - Tageskurse und Stammdaten ueber das freie Paket ``yfinance``
  (Kurse ~15 Min verzoegert; fuer Tagesschluss-Analysen ausreichend).
* ``CsvQuelle``    - Kurs-Schnappschuesse als CSV, z. B. die Demo-Daten im Repo.
  Damit laeuft alles offline, reproduzierbar und in Tests.

Beide liefern einen DataFrame mit den Spalten Open, High, Low, Close, Volume
und einem aufsteigenden Datumsindex.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import pandas as pd

SPALTEN = ["Open", "High", "Low", "Close", "Volume"]


class DatenFehler(RuntimeError):
    pass


def normalisieren(df: pd.DataFrame) -> pd.DataFrame:
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    fehlend = [s for s in SPALTEN if s not in df.columns]
    if fehlend:
        raise DatenFehler(f"Spalten fehlen: {fehlend}")
    df = df[SPALTEN].copy()
    df.index = pd.to_datetime(df.index).tz_localize(None) if getattr(df.index, "tz", None) else pd.to_datetime(df.index)
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df.dropna(subset=["Open", "High", "Low", "Close"])


@dataclass
class Stammdaten:
    """Optionale Fundamentaldaten. Fehlende Felder bleiben None und werden
    in der Bewertung als 'nicht bewertet' gefuehrt, nie geschaetzt."""

    name: str | None = None
    waehrung: str | None = None
    sektor: str | None = None
    kgv: float | None = None            # trailing P/E
    kgv_erwartet: float | None = None   # forward P/E
    umsatzwachstum: float | None = None # Vorjahresvergleich, 0.12 = +12 %
    gewinnmarge: float | None = None
    verschuldung: float | None = None   # Debt/Equity in %
    naechste_zahlen: pd.Timestamp | None = None
    quelle: str = "keine"
    extra: dict = field(default_factory=dict)


class CsvQuelle:
    """Liest ``<ordner>/<TICKER>.csv`` (Punkte im Ticker werden zu ``_``)."""

    def __init__(self, ordner: str, stammdaten: dict[str, Stammdaten] | None = None,
                 fx: dict[str, float] | None = None):
        self.ordner = ordner
        self._fx = fx or {}
        self._stamm = stammdaten or {}
        self.name = f"CSV-Schnappschuss ({os.path.basename(os.path.normpath(ordner))})"

    def kurse(self, ticker: str) -> pd.DataFrame:
        pfad = os.path.join(self.ordner, ticker.replace(".", "_").replace("^", "") + ".csv")
        if not os.path.exists(pfad):
            raise DatenFehler(f"Keine Datei für {ticker}: {pfad}")
        df = pd.read_csv(pfad, index_col=0, parse_dates=True)
        return normalisieren(df)

    def stammdaten(self, ticker: str) -> Stammdaten:
        return self._stamm.get(ticker, Stammdaten(quelle="offline: keine Fundamentaldaten"))

    def fx(self, waehrung: str | None) -> tuple[float, str]:
        """Euro je Einheit der Kurswährung. Offline aus fester Tabelle (Annahme!)."""
        if not waehrung or waehrung == "EUR":
            return 1.0, "EUR"
        if waehrung in self._fx:
            return self._fx[waehrung], f"feste Annahme {waehrung}/EUR (Schnappschuss)"
        raise DatenFehler(f"Kein Wechselkurs für {waehrung} hinterlegt")

    def verfuegbar(self) -> list[str]:
        return sorted(f[:-4].replace("_", ".") for f in os.listdir(self.ordner) if f.endswith(".csv"))


class YahooQuelle:
    """Live-Daten ueber yfinance. Wird erst beim Gebrauch importiert, damit der
    Rest des Pakets (und alle Tests) ohne Netz und ohne yfinance laufen."""

    name = "Yahoo Finance via yfinance (verzoegert)"

    def __init__(self, zeitraum: str = "2y"):
        self.zeitraum = zeitraum

    def _yf(self):
        try:
            import yfinance as yf  # noqa: WPS433
        except ImportError as ex:  # pragma: no cover
            raise DatenFehler("yfinance fehlt: pip install yfinance") from ex
        return yf

    def kurse(self, ticker: str) -> pd.DataFrame:
        yf = self._yf()
        df = yf.download(ticker, period=self.zeitraum, interval="1d",
                         auto_adjust=False, progress=False)
        if df is None or df.empty:
            raise DatenFehler(f"Keine Kursdaten für {ticker}")
        return normalisieren(df)

    def fx(self, waehrung: str | None) -> tuple[float, str]:  # pragma: no cover - Netz
        if not waehrung or waehrung == "EUR":
            return 1.0, "EUR"
        teiler = 1.0
        if waehrung in ("GBp", "GBX"):
            waehrung, teiler = "GBP", 100.0
        yf = self._yf()
        df = yf.download(f"EUR{waehrung}=X", period="5d", progress=False)
        if df is None or df.empty:
            raise DatenFehler(f"Wechselkurs EUR/{waehrung} nicht abrufbar")
        kurs = float(normalisieren(df)["Close"].iloc[-1])
        return 1.0 / kurs / teiler, f"EUR/{waehrung} {kurs:.4f} (yfinance)"

    def stammdaten(self, ticker: str) -> Stammdaten:  # pragma: no cover - Netz
        yf = self._yf()
        try:
            info = yf.Ticker(ticker).info or {}
        except Exception:
            return Stammdaten(quelle="yfinance: nicht abrufbar")
        termin = None
        for key in ("earningsTimestampStart", "earningsTimestamp"):
            if info.get(key):
                termin = pd.Timestamp(info[key], unit="s")
                break
        return Stammdaten(
            name=info.get("longName") or info.get("shortName"),
            waehrung=info.get("currency"),
            sektor=info.get("sector"),
            kgv=info.get("trailingPE"),
            kgv_erwartet=info.get("forwardPE"),
            umsatzwachstum=info.get("revenueGrowth"),
            gewinnmarge=info.get("profitMargins"),
            verschuldung=info.get("debtToEquity"),
            naechste_zahlen=termin,
            quelle="yfinance (Yahoo Finance)",
        )
