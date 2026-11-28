"""Erzeugt das interaktive Dashboard: EINE HTML-Datei, die ohne Server im
Browser läuft. Die Analyse-Ergebnisse stecken als JSON in der Datei."""

from __future__ import annotations

import json
import os
from datetime import datetime

from .veroeffentlichung import Offenlegung
from .veroeffentlichung.pruefung import freigabe, pruefen
from .veroeffentlichung.recht import zeitstempel
from .veroeffentlichung.texte import facebook, instagram, linkedin, x_thread

VORLAGE = os.path.join(os.path.dirname(__file__), "dashboard_vorlage.html")


def _posts(a: dict, o: Offenlegung, jetzt: datetime) -> dict:
    a = dict(a)
    a["datenstand_de"] = datetime.strptime(a["datenstand"], "%Y-%m-%d").strftime("%d.%m.%Y")
    a["quelle_kurz"] = "Yahoo Finance (verzögert)" if "yfinance" in a["quelle"].lower() else a["quelle"]
    erstellt = zeitstempel(jetzt)
    texte = {"facebook": facebook(a, o, erstellt), "instagram": instagram(a, o, erstellt),
             "x": "\n\n---\n\n".join(x_thread(a, o, erstellt)), "linkedin": linkedin(a, o, erstellt)}
    pr = {}
    for k, t in texte.items():
        b = pruefen(t, k, szenarien_im_text=k != "linkedin")
        pr[k] = {"freigabe": freigabe(b), "befunde": b}
    return {"texte": texte, "pruefung": pr}


def erzeugen(ergebnisse: list[dict], pfad: str, kapital: float, o: Offenlegung | None = None,
             jetzt: datetime | None = None) -> str:
    o = o or Offenlegung()
    jetzt = jetzt or datetime.now()
    werte = []
    for a in ergebnisse:
        if "fehler" in a:
            werte.append(a)
            continue
        a = dict(a)
        a["posts"] = _posts(a, o, jetzt)
        a.pop("faecher_roh", None)
        werte.append(a)
    gueltig = [w for w in werte if "fehler" not in w]
    daten = {
        "quelle": gueltig[0]["quelle"] if gueltig else "",
        "stand": max(w["datenstand"] for w in gueltig).split("-")[::-1] if gueltig else "",
        "erzeugt": zeitstempel(jetzt),
        "kapital": kapital,
        "werte": werte,
    }
    daten["stand"] = ".".join(daten["stand"]) if gueltig else ""
    with open(VORLAGE, encoding="utf-8") as f:
        html = f.read()
    roh = json.dumps(daten, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace("/*__DATEN__*/null", roh)
    os.makedirs(os.path.dirname(os.path.abspath(pfad)), exist_ok=True)
    with open(pfad, "w", encoding="utf-8") as f:
        f.write(html)
    return pfad
