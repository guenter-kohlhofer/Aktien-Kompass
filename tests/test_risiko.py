import pytest

from aktien_kompass.regeln import STANDARD
from aktien_kompass.risiko import crv, heat, ko_check, positionsgroesse, r_vielfaches, tranche2_stueck


def test_stueck_aus_risikobudget():
    # 10.000 EUR, 2,5 % Risiko = 250 EUR; Abstand 5 -> 50 Stueck
    p = positionsgroesse(10_000, 50, 45, STANDARD, atr14=2.5)
    assert p.stueck == 50
    assert p.risiko_eur == 250
    assert p.handelbar


def test_konzentrationsdeckel_greift():
    # winziger Stop -> riesige Stueckzahl -> Deckel 25 % = 2.500 EUR / 100 = 25 Stueck
    p = positionsgroesse(10_000, 100, 99, STANDARD, atr14=0.5)
    assert p.stueck == 25
    assert "Konzentration" in p.begrenzt_durch


def test_hochvola_deckel_20_prozent():
    p = positionsgroesse(10_000, 100, 99, STANDARD, atr14=0.5, vola30=1.2)
    assert p.stueck == 20


def test_mindest_ordervolumen_sperrt():
    p = positionsgroesse(1_000, 50, 40, STANDARD, atr14=5)  # 25 EUR Risiko -> 2 Stueck = 100 EUR
    assert not p.handelbar
    assert any("nicht kleiner handeln" in h for h in p.hinweise)


def test_stop_zu_eng_sperrt():
    p = positionsgroesse(10_000, 50, 49, STANDARD, atr14=2)  # 0,5 x ATR
    assert not p.handelbar


def test_ruin_deckel_begrenzt_risiko():
    p = positionsgroesse(10_000, 50, 45, STANDARD, atr14=2.5, risiko_pct=0.10)
    assert p.risiko_eur <= 500


def test_drawdown_bremse_halbiert():
    p = positionsgroesse(10_000, 50, 45, STANDARD, atr14=2.5, drawdown=-0.16)
    assert p.risiko_eur == 125


def test_stop_ueber_einstieg_fehler():
    with pytest.raises(ValueError):
        positionsgroesse(10_000, 50, 55, STANDARD)


def test_crv_und_r():
    assert crv(100, 90, 130) == 3
    assert r_vielfaches(100, 90, 90) == -1


def test_tranche2_gegen_restbudget():
    # Beispiel aus dem Regelwerk: zweite Tranche hoeher gekauft -> weniger Stueck als die erste
    s = tranche2_stueck(8_000, STANDARD.mit(risiko_je_trade=0.025), 111.74, 13.50, 9.67)
    assert s == 23


def test_ko_check():
    assert not ko_check(100, 95, 2, STANDARD)["ok"]
    assert ko_check(100, 85, 2, STANDARD)["ok"]


def test_heat_deckel():
    assert heat(10_000, [500, 500], 250, STANDARD)["ok"]
    assert not heat(10_000, [1000, 400], 250, STANDARD)["ok"]
