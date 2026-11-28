"""Beitragsgrafik 1080 x 1350 (Hochformat für Facebook und Instagram).

Gestaltung nach Kanal-Vorgabe: dunkles Design, Korallenrot als einzige
Akzentfarbe, ruhig statt grell, wenig Text, kein Kleingedrucktes außer der
Pflichtzeile. Statt einer leeren Fläche liegt der echte Kursverlauf als
abgedunkelter Hintergrund unter dem Inhalt. Optional: eigenes Foto.
"""

from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

B, H = 1080, 1350
GRUND = (24, 26, 30)
TEXT = (236, 236, 236)
GRAU = (150, 154, 160)
KORALLE = (255, 111, 97)
GRUEN = (92, 184, 140)
ROT = (226, 92, 92)
GELB = (230, 190, 90)

_KANDIDATEN = {
    "fett": ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
             "/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/System/Library/Fonts/Supplemental/Arial Bold.ttf"],
    "normal": ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
               "/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
               "/System/Library/Fonts/Supplemental/Arial.ttf"],
}


def schrift(art: str, groesse: int):
    for pfad in _KANDIDATEN[art]:
        if os.path.exists(pfad):
            return ImageFont.truetype(pfad, groesse)
    return ImageFont.load_default(groesse)


def _de(x: float) -> str:
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _hintergrund(a: dict, foto: str | None) -> Image.Image:
    if foto and os.path.exists(foto):
        img = Image.open(foto).convert("RGB")
        f = max(B / img.width, H / img.height)
        img = img.resize((int(img.width * f) + 1, int(img.height * f) + 1))
        img = img.crop(((img.width - B) // 2, (img.height - H) // 2, (img.width - B) // 2 + B, (img.height - H) // 2 + H))
    else:
        img = Image.new("RGB", (B, H), GRUND)
        d = ImageDraw.Draw(img)
        c = a["chart"]["close"]
        lo, hi = min(c), max(c)
        pts = [(i / (len(c) - 1) * B, H * 0.88 - (v - lo) / (hi - lo + 1e-9) * H * 0.62) for i, v in enumerate(c)]
        d.polygon(pts + [(B, H), (0, H)], fill=(34, 37, 43))
        d.line(pts, fill=(70, 74, 82), width=5)
        img = img.filter(ImageFilter.GaussianBlur(2))
    # oben und unten stark abdunkeln, Mitte sichtbar lassen
    maske = Image.new("L", (1, H))
    for y in range(H):
        t = y / H
        dunkel = 235 if t < 0.12 or t > 0.86 else int(150 + 85 * max(0, (0.30 - t) / 0.18, (t - 0.68) / 0.18))
        maske.putpixel((0, y), max(120, min(235, dunkel)))
    schwarz = Image.new("RGB", (B, H), (12, 13, 16))
    return Image.composite(schwarz, img, maske.resize((B, H)))


PHASEN_NAMEN = {1: "Boden", 2: "Aufwärts", 3: "Gipfel", 4: "Abwärts"}


def _phasen(d: ImageDraw.ImageDraw, y: int, aktiv: int):
    """Vier Felder 1-4 nebeneinander, die aktuelle Phase in Koralle."""
    links, rechts, luecke = 70, B - 70, 16
    breite = (rechts - links - 3 * luecke) / 4
    for i in range(1, 5):
        x0 = links + (i - 1) * (breite + luecke)
        an = i == aktiv
        d.rounded_rectangle((x0, y, x0 + breite, y + 150), radius=18,
                            fill=KORALLE if an else (34, 37, 43),
                            outline=None if an else (58, 62, 70), width=2)
        farbe = (20, 20, 22) if an else GRAU
        d.text((x0 + breite / 2, y + 60), str(i), font=schrift("fett", 72), fill=farbe, anchor="mm")
        d.text((x0 + breite / 2, y + 120), PHASEN_NAMEN[i], font=schrift("fett" if an else "normal", 30),
               fill=farbe, anchor="mm")


def _staerke(d: ImageDraw.ImageDraw, y: int, wert: int):
    """Zehn Balken, so viele gefuellt wie die Staerke."""
    links, rechts, luecke = 70, B - 70, 10
    breite = (rechts - links - 9 * luecke) / 10
    for i in range(10):
        x0 = links + i * (breite + luecke)
        d.rounded_rectangle((x0, y, x0 + breite, y + 34), radius=8,
                            fill=KORALLE if i < wert else (52, 56, 64))


def grafik(a: dict, pfad: str, kanal: str = "Aktien-Kompass", foto: str | None = None) -> str:
    img = _hintergrund(a, foto)
    d = ImageDraw.Draw(img)
    w = a.get("waehrung") or ""

    d.text((70, 62), kanal.upper(), font=schrift("fett", 30), fill=KORALLE)
    d.text((70, 104), f"Kurse Stand {a['datenstand_de']}", font=schrift("normal", 26), fill=GRAU)

    d.text((70, 190), a["name"], font=schrift("fett", 76 if len(a["name"]) < 18 else 58), fill=TEXT)
    d.text((70, 285), a["ticker"], font=schrift("normal", 36), fill=GRAU)

    d.text((70, 385), "TRENDPHASE", font=schrift("fett", 28), fill=GRAU)
    _phasen(d, 430, a["phase"]["nr"])
    d.text((70, 625), "STÄRKE", font=schrift("fett", 28), fill=GRAU)
    d.text((B - 70, 640), f"{a['staerke']} / 10", font=schrift("fett", 44), fill=TEXT, anchor="rm")
    _staerke(d, 675, a["staerke"])

    status = {"aktiv": "Auslöser aktiv", "aktiv_pruefen": "Auslöser aktiv", "gesperrt": "Auslöser, gesperrt",
              "ohne_volumen": "Ausbruch ohne Volumen", "beobachten": "Trend intakt · beobachten",
              "kein_setup": "Kein Aufwärtstrend"}.get(a["status"], a["status"])
    d.text((B // 2, 800), status, font=schrift("fett", 44), fill=KORALLE, anchor="mm")

    sz = a["szenarien"]
    y = 880
    for farbe, name, key in ((GRUEN, "Bull", "bull"), (GELB, "Base", "base"), (ROT, "Bear", "bear")):
        d.rounded_rectangle((70, y, B - 70, y + 78), radius=14, fill=(30, 32, 38))
        d.rounded_rectangle((70, y, 82, y + 78), radius=6, fill=farbe)
        d.text((110, y + 39), name, font=schrift("fett", 36), fill=TEXT, anchor="lm")
        d.text((B - 100, y + 39), f"{_de(sz[key]['kurs'])} {w}", font=schrift("fett", 36), fill=TEXT, anchor="rm")
        y += 96
    d.text((70, y + 8), "Bandbreite 3 Monate · Simulation ohne Richtung · keine Kursziele",
           font=schrift("normal", 26), fill=GRAU)
    d.text((70, H - 70), "Keine Anlageberatung · Details und Offenlegung im Beitragstext",
           font=schrift("normal", 26), fill=GRAU)
    os.makedirs(os.path.dirname(os.path.abspath(pfad)), exist_ok=True)
    img.save(pfad, "PNG", optimize=True)
    return pfad
