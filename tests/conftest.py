import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


def _kurse(n=400, drift=0.001, seed=1, start=100.0, vol=0.015):
    rng = np.random.default_rng(seed)
    r = rng.normal(drift, vol, n)
    close = start * np.exp(np.cumsum(r))
    idx = pd.bdate_range("2025-01-01", periods=n)
    hoch = close * (1 + rng.uniform(0, 0.01, n))
    tief = close * (1 - rng.uniform(0, 0.01, n))
    return pd.DataFrame({"Open": close, "High": hoch, "Low": tief, "Close": close,
                         "Volume": rng.integers(900_000, 1_100_000, n).astype(float)}, index=idx)


class FakeQuelle:
    name = "Test"

    def __init__(self, daten):
        self.daten = daten

    def kurse(self, t):
        return self.daten[t]

    def stammdaten(self, t):
        from aktien_kompass.daten import Stammdaten
        return Stammdaten(name=t, waehrung="EUR")

    def fx(self, w):
        return 1.0, "EUR"


@pytest.fixture
def kurse():
    return _kurse


@pytest.fixture
def quelle():
    auf = _kurse(drift=0.002, seed=3)
    # letzter Tag: klarer Ausbruch mit Volumen
    auf.iloc[-1, auf.columns.get_loc("Close")] = auf["High"].iloc[-16:-1].max() * 1.02
    auf.iloc[-1, auf.columns.get_loc("High")] = auf["Close"].iloc[-1] * 1.005
    auf.iloc[-1, auf.columns.get_loc("Volume")] = 3_000_000.0
    ab = _kurse(drift=-0.002, seed=4)
    markt = _kurse(drift=0.0005, seed=5)
    return FakeQuelle({"AUF": auf, "AB": ab, "MARKT": markt})
