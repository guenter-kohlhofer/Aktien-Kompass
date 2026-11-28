import math

from aktien_kompass.analyse import analysiere, rangliste
from aktien_kompass.indikatoren import atr, kennzahlen
from aktien_kompass.regeln import STANDARD
from aktien_kompass.szenarien import szenarien


def test_kennzahlen_trigger_ohne_heute(kurse):
    df = kurse()
    k = kennzahlen(df, STANDARD)
    assert k["trigger"] == df["High"].iloc[-16:-1].max()
    assert k["atr14"] > 0


def test_atr_konstante_spanne():
    import pandas as pd
    df = pd.DataFrame({"High": [11.0] * 20, "Low": [9.0] * 20, "Close": [10.0] * 20})
    assert atr(df, 14).iloc[-1] == 2.0


def test_ausbruch_wird_erkannt(quelle):
    a = analysiere("AUF", quelle, benchmark="MARKT", regime_index="MARKT")
    gates = {g["name"].split(" (")[0]: g["status"] for g in a["gates"]}
    assert gates["Stage 2"] == "ok"
    assert gates["Auslöser"] == "ok"
    assert gates["Volumen-Gate"] == "ok"
    assert a["status"] in ("aktiv", "aktiv_pruefen", "gesperrt")


def test_abwaertstrend_kein_setup(quelle):
    a = analysiere("AB", quelle, benchmark="MARKT", regime_index="MARKT")
    assert a["status"] == "kein_setup"
    assert a["score"] < 50


def test_fundament_fehlt_wird_nicht_geschaetzt(quelle):
    a = analysiere("AUF", quelle)
    assert a["saeulen"]["fundament"] is None
    assert "fundament" in a["nicht_bewertet"]


def test_rangliste_sortiert_aktive_zuerst(quelle):
    r = rangliste(["AB", "AUF", "GIBTSNICHT"], quelle, benchmark="MARKT", regime_index="MARKT")
    assert r[0]["ticker"] == "AUF"
    assert any("fehler" in e for e in r)


def test_szenarien_ohne_richtung(kurse):
    df = kurse(drift=0.0, seed=7)
    sz = szenarien(df["Close"], 100.0, 95.0, horizont=60)
    assert sz["bear"]["kurs"] < sz["base"]["kurs"] < sz["bull"]["kurs"]
    assert 0 < sz["p_stop"] < 1
    # ohne Drift darf der Mittelwert nach Regel nicht deutlich positiv sein
    assert sz["r_mittel_ohne_richtung"] < 0.25
    assert not math.isnan(sz["p_ueber_2r"])
