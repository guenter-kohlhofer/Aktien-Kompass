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


def _bogen(d: ImageDraw.ImageDraw, mitte, r, wert):
    x, y = mitte
    box = (x - r, y - r, x + r, y + r)
    d.arc(box, 135, 405, fill=(60, 63, 70), width=26)
    d.arc(box, 135, 135 + 270 * max(0.0, min(1.0, wert / 100)), fill=KORALLE, width=26)


def grafik(a: dict, pfad: str, kanal: str = "Aktien-Kompass", foto: str | None = None) -> str:
    img = _hintergrund(a, foto)
    d = ImageDraw.Draw(img)
    w = a.get("waehrung") or ""

    d.text((70, 62), kanal.upper(), font=schrift("fett", 30), fill=KORALLE)
    d.text((70, 104), f"Kurse Stand {a['datenstand_de']}", font=schrift("normal", 26), fill=GRAU)

    d.text((70, 190), a["name"], font=schrift("fett", 76 if len(a["name"]) < 18 else 58), fill=TEXT)
    d.text((70, 285), a["ticker"], font=schrift("normal", 36), fill=GRAU)

    _bogen(d, (B // 2, 560), 170, a["score"])
    d.text((B // 2, 545), str(round(a["score"])), font=schrift("fett", 140), fill=TEXT, anchor="mm")
    d.text((B // 2, 650), "SCORE / 100", font=schrift("normal", 28), fill=GRAU, anchor="mm")

    status = {"aktiv": "Auslöser aktiv", "aktiv_pruefen": "Auslöser aktiv", "gesperrt": "Auslöser, gesperrt",
              "ohne_volumen": "Ausbruch ohne Volumen", "beobachten": "Trend intakt · beobachten",
              "kein_setup": "Kein Aufwärtstrend"}.get(a["status"], a["status"])
    d.text((B // 2, 790), status, font=schrift("fett", 44), fill=KORALLE, anchor="mm")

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
