"""Regel-Parameter des Aktien-Kompass.

Jede Zahl hier ist eine Regel aus einem bestehenden, schriftlich dokumentierten
Swing-Trading-Regelwerk (Fassung Herbst 2026). Die Zahlen stehen an EINER Stelle,
damit Code und Regelwerk nicht auseinanderlaufen. Wo eine Zahl nicht gemessen,
sondern gesetzt ist, steht das daneben.

Alle Werte lassen sich beim Aufruf ueberschreiben (siehe ``Regeln.mit``).
"""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Regeln:
    # --- Auswahl (Stage 2 nach Weinstein, vereinfachte Fassung) ---------------
    sma_lang: int = 200            # Kurs ueber SMA200 UND SMA200 steigend
    sma_steigung_tage: int = 20    # "steigend" = SMA200 heute > SMA200 vor 20 Handelstagen

    # --- Ausloeser ------------------------------------------------------------
    trigger_tage: int = 15         # Schluss ueber dem Hoch der letzten 15 Handelstage
    vol_tage: int = 28             # Volumen-Gate: Tagesvolumen / Durchschnitt 28 Vortage
    vol_gate: float = 1.00         # >= 100 %  (einzige Auswahlregel mit gemessenem Eigenwert)
    stufe1_k_atr: float = 0.5      # Intraday-Stufe 1: Stop-Buy bei Trigger + 0,5 x ATR14, halbe Groesse

    # --- Risiko ---------------------------------------------------------------
    atr_tage: int = 14
    stop_atr: float = 2.0          # Stop = Einstieg - 2,0 x ATR14 (gemessenes Optimum im Backtest)
    stop_atr_min: float = 1.5      # Mindest-Stopabstand 1,5 x ATR14
    risiko_je_trade: float = 0.025 # 1R = 2,5 % des Arbeitskapitals
    ruin_ceiling: float = 0.05     # nie mehr als 5 % Verlust je Trade
    heat_deckel: float = 0.15      # Summe aller offenen Risiken <= 15 % des Kapitals
    konzentration: float = 0.25    # max. 25 % des Depots in einem Titel ...
    konzentration_hochvola: float = 0.20   # ... bzw. 20 % bei Volatilitaet > 100 % p. a.
    hochvola_schwelle: float = 1.00
    min_ordervolumen: float = 500.0        # darunter frisst die Gebuehr die Erwartung
    ko_abstand_atr: float = 6.0    # Hebelprodukte: KO-Schwelle >= 6 x ATR14 unter dem Stop
    drawdown_bremse: float = 0.15  # ab -15 % vom Depot-Hoch: Risiko halbieren, Pause

    # --- Termine --------------------------------------------------------------
    earnings_sperre_tage: int = 14 # keine Neueroeffnung im Earnings-Fenster (Kalendertage, konservativ)

    # --- Ausstieg -------------------------------------------------------------
    max_haltedauer: int = 250      # Halten bis Stop oder 250 Handelstage, kein Zielkurs

    # --- Markt-Regime (Gate 0) ------------------------------------------------
    regime_ema_kurz: int = 10      # Index EMA10 > EMA20 = gruen
    regime_ema_lang: int = 20

    def mit(self, **aenderungen) -> "Regeln":
        """Kopie mit geaenderten Werten, z. B. ``Regeln().mit(risiko_je_trade=0.01)``."""
        return replace(self, **aenderungen)


STANDARD = Regeln()


# Kennzahlen aus dem Backtest des Regelwerks. Sie stehen hier, damit Szenarien
# und Texte ehrlich bleiben: das System verliert die meisten Einzeltrades.
# Quelle: eigene Backtest-Reihe (156-199 Werte, 2016-2026, Ueberlebens-Bias
# dokumentiert). Keine Garantie fuer die Zukunft.
SYSTEM_KENNZAHLEN = {
    "trefferquote": 0.214,          # ohne Trail, Halten bis 250 HT: ~4 von 5 Trades verlieren
    "erwartung_r_netto": 0.152,     # Durchschnitt je Trade in R, nach Kosten und Steuer
    "mittlere_verlustserie": 5.9,
    "quelle": "Backtest des Regelwerks, Stand 08/2026; Überlebens-Bias nicht entfernt",
}
