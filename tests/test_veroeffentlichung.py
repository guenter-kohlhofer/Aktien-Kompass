from datetime import date, datetime

from aktien_kompass.analyse import analysiere
from aktien_kompass.veroeffentlichung import Offenlegung, paket, protokollieren
from aktien_kompass.veroeffentlichung.pruefung import freigabe, pruefen
from aktien_kompass.veroeffentlichung.texte import fett


def test_unicode_fett():
    assert fett("Ab1") == "𝗔𝗯𝟭"
    assert fett("Ä") == "Ä"


def test_paket_besteht_pruefung(quelle, tmp_path):
    a = analysiere("AUF", quelle, benchmark="MARKT", regime_index="MARKT")
    r = paket(a, str(tmp_path), Offenlegung(ersteller="Test Person"), jetzt=datetime(2026, 11, 28, 9, 30))
    assert r["freigabe"], r["pruefung"]
    fb = open(f"{r['ordner']}/facebook.txt", encoding="utf-8").read()
    assert "Test Person" in fb and "KEINE Position" in fb and "28.11.2026, 09:30 MEZ" in fb
    assert (tmp_path / "2026-11-28_AUF" / "grafik.png").exists()


def test_position_wird_offengelegt(quelle, tmp_path):
    a = analysiere("AUF", quelle)
    r = paket(a, str(tmp_path), Offenlegung(position="long"))
    fb = open(f"{r['ordner']}/facebook.txt", encoding="utf-8").read()
    assert "Interessenkonflikt" in fb and "long" in fb


def test_verbotene_formulierung_stoppt():
    text = "Jetzt kaufen! Garantiert 🚀 Ersteller: x KEINE Position 28.11.2026, 09:30 MEZ Stand Totalverlust Quellen: y"
    b = pruefen(text)
    assert not freigabe(b)
    assert sum(x["regel"] == "Formulierung" for x in b) >= 2


def test_pflichtangaben_fehlen():
    b = pruefen("Ein schöner Text über eine Aktie.")
    regeln = {x["regel"] for x in b}
    assert "Pflichtangabe:ersteller" in regeln and "Pflichtangabe:position" in regeln


def test_parteiname_stoppt_ausser_in_quellen():
    basis = "Ersteller: x KEINE Position 28.11.2026, 09:30 MEZ Stand Totalverlust Bandbreite "
    assert not freigabe(pruefen(basis + "Die FPÖ sagt ... Quellen: y"))
    assert freigabe(pruefen(basis + "Quellen: ORF"))


def test_sperrfrist_eigener_trade():
    text = "Ersteller: x KEINE Position 28.11.2026, 09:30 MEZ Stand Totalverlust Bandbreite Quellen: y"
    b = pruefen(text, ticker="AUF", eigene_trades=[{"ticker": "AUF", "datum": "2026-11-27"}],
                heute=date(2026, 11, 28))
    assert any(x["regel"] == "Sperrfrist" for x in b)


def test_fruehere_analysen_aus_protokoll(quelle, tmp_path):
    a = analysiere("AUF", quelle)
    prot = tmp_path / "prot.jsonl"
    protokollieren(a, str(prot), datetime(2026, 6, 1, 10, 0))
    r = paket(a, str(tmp_path / "out"), protokoll=str(prot), jetzt=datetime(2026, 11, 28, 9, 0))
    fb = open(f"{r['ordner']}/facebook.txt", encoding="utf-8").read()
    assert "01.06.2026" in fb
