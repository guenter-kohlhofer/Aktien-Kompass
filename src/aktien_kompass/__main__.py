"""Kommandozeile.

Beispiele:
  python -m aktien_kompass demo                       # alles offline mit Demo-Daten
  python -m aktien_kompass bewerten NVDA SAP.DE OMV.VI --kapital 8500
  python -m aktien_kompass dashboard NVDA ASML MSFT --kapital 8500
  python -m aktien_kompass beitrag NVDA --ersteller "Vorname Nachname" --position keine
  python -m aktien_kompass risiko --kapital 8500 --einstieg 120 --stop 110 --atr 4
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from .analyse import analysiere, rangliste
from .regeln import STANDARD


def _quelle(args):
    if args.offline:
        from .demo import demo_quelle
        return demo_quelle(), "SPY", "SPY"
    from .daten import YahooQuelle
    return YahooQuelle(), "SPY", "^NDX"


def _offenlegung(args):
    from .veroeffentlichung import Offenlegung
    return Offenlegung(ersteller=args.ersteller, kanal=args.kanal, position=args.position,
                       weitere_konflikte=args.konflikte)


def _tabelle(erg: list[dict]) -> str:
    z = [f"{'Wert':10} {'Phase':12} {'Stärke':>6}  {'Status':40} {'Einstieg':>10} {'Stop':>10} {'Stück':>6} {'Einsatz €':>10}",
         "-" * 100]
    for e in erg:
        if "fehler" in e:
            z.append(f"{e['ticker']:10}  FEHLER: {e['fehler']}")
            continue
        v = e["einstieg"][0]
        p = v["position"]
        z.append(f"{e['ticker']:10} {str(e['phase']['nr']) + ' ' + e['phase']['name']:12} {e['staerke']:>4}/10  {e['status_text'][:40]:40} {v['einstieg']:>10.2f} "
                 f"{v['stop']:>10.2f} {p['stueck']:>6} {p['einsatz_eur']:>10.0f}")
    return "\n".join(z)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aktien_kompass", description="Regelbasierte Aktienbewertung")
    ap.add_argument("--offline", action="store_true", help="Demo-Daten statt Yahoo Finance")
    ap.add_argument("--kapital", type=float, default=10_000.0, help="Arbeitskapital in Euro")
    ap.add_argument("--risiko", type=float, default=None, help="Risiko je Trade in Prozent (Standard 2,5)")
    ap.add_argument("--ausgabe", default="ausgabe", help="Zielordner")
    ap.add_argument("--ersteller", default="Max Mustermann")
    ap.add_argument("--kanal", default="Aktien-Kompass")
    ap.add_argument("--position", default="keine", help="eigene Position im Wert: keine | long | short ...")
    ap.add_argument("--konflikte", default="keine")
    sub = ap.add_subparsers(dest="befehl", required=True)
    for name in ("bewerten", "dashboard"):
        p = sub.add_parser(name)
        p.add_argument("ticker", nargs="+")
    p = sub.add_parser("beitrag")
    p.add_argument("ticker")
    p.add_argument("--hook", type=int, default=0, help="Hook-Variante 0, 1 oder 2")
    p.add_argument("--foto", default=None, help="optionales Hintergrundfoto")
    sub.add_parser("demo")
    p = sub.add_parser("risiko")
    p.add_argument("--einstieg", type=float, required=True)
    p.add_argument("--stop", type=float, required=True)
    p.add_argument("--atr", type=float, default=None)
    args = ap.parse_args(argv)

    regeln = STANDARD if args.risiko is None else STANDARD.mit(risiko_je_trade=args.risiko / 100)

    if args.befehl == "risiko":
        from .risiko import positionsgroesse
        pos = positionsgroesse(args.kapital, args.einstieg, args.stop, regeln, atr14=args.atr)
        print(json.dumps(pos.als_dict(), ensure_ascii=False, indent=2))
        return 0

    if args.befehl == "demo":
        args.offline = True
        from .demo import WERTE
        ticker = [t for t in WERTE if t != "SPY"]
        quelle, bench, reg = _quelle(args)
        erg = rangliste(ticker, quelle, kapital=args.kapital, regeln=regeln, benchmark=bench, regime_index=reg)
        print(_tabelle(erg))
        from .dashboard import erzeugen
        pfad = erzeugen(erg, os.path.join(args.ausgabe, "dashboard.html"), args.kapital, _offenlegung(args))
        from .veroeffentlichung import paket
        bestes = next(e for e in erg if "fehler" not in e)
        r = paket(bestes, os.path.join(args.ausgabe, "beitraege"), _offenlegung(args))
        print(f"\nDashboard: {pfad}\nBeitrags-Paket: {r['ordner']} (Prüfung {'bestanden' if r['freigabe'] else 'NICHT bestanden'})")
        return 0

    quelle, bench, reg = _quelle(args)
    if args.befehl == "bewerten":
        print(_tabelle(rangliste(args.ticker, quelle, kapital=args.kapital, regeln=regeln,
                                 benchmark=bench, regime_index=reg)))
    elif args.befehl == "dashboard":
        from .dashboard import erzeugen
        erg = rangliste(args.ticker, quelle, kapital=args.kapital, regeln=regeln, benchmark=bench, regime_index=reg)
        print(_tabelle(erg))
        print("Dashboard:", erzeugen(erg, os.path.join(args.ausgabe, "dashboard.html"), args.kapital, _offenlegung(args)))
    elif args.befehl == "beitrag":
        from .veroeffentlichung import paket
        a = analysiere(args.ticker, quelle, kapital=args.kapital, regeln=regeln, benchmark=bench, regime_index=reg)
        r = paket(a, os.path.join(args.ausgabe, "beitraege"), _offenlegung(args), hook_index=args.hook, foto=args.foto)
        print(f"Beitrags-Paket: {r['ordner']}")
        for kanal, p in r["pruefung"].items():
            print(f"  [{'OK' if p['freigabe'] else 'STOPP'}] {kanal}")
            for b in p["befunde"]:
                print(f"      {b['stufe']}: {b['text']}")
        print("Es wurde nichts gepostet. Vor dem Posten FREIGABE.txt abarbeiten.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
