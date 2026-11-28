from aktien_kompass.__main__ import main


def test_demo_lauf_komplett(tmp_path, capsys):
    assert main(["--ausgabe", str(tmp_path), "demo"]) == 0
    assert (tmp_path / "dashboard.html").exists()
    html = (tmp_path / "dashboard.html").read_text(encoding="utf-8")
    assert "/*__DATEN__*/" not in html and "NVIDIA" in html
    assert "Prüfung bestanden" in capsys.readouterr().out
