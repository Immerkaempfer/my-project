"""Erzeugt die Bildschirm- und Schild-Texturen fuer die Szene (PIL)."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "textures")
os.makedirs(OUT, exist_ok=True)
F = "/usr/share/fonts/opentype/inter/"


def font(w, size):
    return ImageFont.truetype(F + {"thin": "Inter-Light.otf", "reg": "Inter-Regular.otf",
                                   "med": "Inter-Medium.otf", "semi": "Inter-SemiBold.otf",
                                   "bold": "Inter-Bold.otf"}[w], size)


def spaced(d, xy, text, fnt, fill, spacing=0.0, anchor_right=False):
    x, y = xy
    if anchor_right:
        total = sum(d.textlength(c, font=fnt) + spacing for c in text) - spacing
        x -= total
    for c in text:
        d.text((x, y), c, font=fnt, fill=fill)
        x += d.textlength(c, font=fnt) + spacing
    return x


def background(w, h):
    img = Image.new("RGB", (w, h), (6, 11, 20))
    d = ImageDraw.Draw(img)
    for y in range(h):  # subtle vertical gradient
        t = y / h
        d.line([(0, y), (w, y)], fill=(int(7 + 6 * t), int(13 + 8 * t), int(24 + 12 * t)))
    return img, d


CYAN = (120, 235, 255)
CYAN_D = (40, 120, 150)
WHITE = (232, 240, 248)
GREY = (110, 122, 138)
GREY_D = (48, 58, 72)
AMBER = (255, 176, 60)
RED = (255, 84, 84)


def topbar(d, w, left, right):
    d.rectangle([0, 0, w, 78], fill=(10, 20, 34))
    d.ellipse([40, 26, 66, 52], outline=CYAN, width=4)
    d.ellipse([49, 35, 57, 43], fill=CYAN)
    spaced(d, (88, 22), left, font("semi", 30), WHITE, 3)
    spaced(d, (w - 40, 22), right, font("reg", 30), GREY, 2, anchor_right=True)
    d.line([(0, 78), (w, 78)], fill=(30, 60, 80), width=2)


def left_screen():
    w, h = 1600, 960
    img, d = background(w, h)
    topbar(d, w, "OPTIMA  ·  MENSCHLICHE AUFSICHT", "STATION 001")
    # warning chip
    d.rounded_rectangle([80, 140, 590, 196], radius=28, fill=(60, 38, 8), outline=AMBER, width=3)
    spaced(d, (112, 150), "AKTION ERFORDERLICH", font("semi", 30), AMBER, 3)
    spaced(d, (78, 230), "FREIGABE", font("bold", 150), WHITE, 4)
    spaced(d, (78, 395), "ERFORDERLICH", font("bold", 150), WHITE, 4)
    d.line([(80, 590), (1520, 590)], fill=GREY_D, width=3)
    rows = [("Vorgang", "#48.211"),
            ("Maßnahme", "Automatisierung Logistik Süd"),
            ("Betroffene Stellen", "312"),
            ("Empfehlung der KI", "Zustimmen  ·  99,7 %")]
    y = 620
    for k, v in rows:
        spaced(d, (80, y), k.upper(), font("med", 34), GREY, 3)
        col = CYAN if "KI" in k else WHITE
        spaced(d, (1520, y - 6), v, font("semi", 46), col, 1, anchor_right=True)
        y += 78
    return img


def right_screen():
    w, h = 1600, 960
    img, d = background(w, h)
    topbar(d, w, "IHRE ENTSCHEIDUNG", "30.11.2040  ·  14:07")
    # big glowing confirm button
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rounded_rectangle([90, 150, 1510, 420], radius=40, fill=(40, 150, 190))
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    img = Image.fromarray(__import__("numpy").clip(
        __import__("numpy").asarray(img, dtype="int32") + __import__("numpy").asarray(glow, dtype="int32"), 0, 255).astype("uint8"))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([110, 170, 1490, 400], radius=34, fill=(110, 228, 252))
    tw = d.textlength("ZUSTIMMEN", font=font("bold", 120)) + 8 * 8
    spaced(d, ((w - tw) / 2, 210), "ZUSTIMMEN", font("bold", 120), (4, 24, 36), 8)
    # disabled reject button
    d.rounded_rectangle([110, 450, 1490, 600], radius=30, outline=GREY_D, width=5)
    tw = d.textlength("ABLEHNEN", font=font("semi", 80)) + 6 * 7
    spaced(d, ((w - tw) / 2, 470), "ABLEHNEN", font("semi", 80), GREY_D, 6)
    # lock icon
    lx, ly = 1390, 492
    d.rounded_rectangle([lx, ly + 28, lx + 52, ly + 72], radius=6, fill=GREY_D)
    d.arc([lx + 8, ly, lx + 44, ly + 50], 180, 360, fill=GREY_D, width=7)
    spaced(d, (112, 618), "OPTION FÜR MENSCHLICHE MITARBEITER NICHT VERFÜGBAR", font("med", 30), GREY, 2)
    # stats
    d.line([(110, 690), (1490, 690)], fill=GREY_D, width=3)
    spaced(d, (110, 720), "REAKTIONSZEIT", font("med", 32), GREY, 3)
    spaced(d, (1490, 712), "4,2 s   /   Soll 0,8 s", font("semi", 44), AMBER, 1, anchor_right=True)
    spaced(d, (110, 800), "IHRE EFFIZIENZ", font("med", 32), GREY, 3)
    spaced(d, (1490, 792), "61 %   ▼", font("semi", 44), RED, 1, anchor_right=True)
    d.rounded_rectangle([110, 880, 1490, 900], radius=10, fill=GREY_D)
    d.rounded_rectangle([110, 880, 110 + int(1380 * 0.61), 900], radius=10, fill=RED)
    return img


def wall_sign(text_top, text_big, w=2400, h=600):
    img = Image.new("RGB", (w, h), (2, 4, 7))
    d = ImageDraw.Draw(img)
    spaced(d, (90, 70), text_top, font("med", 92), (150, 175, 190), 14)
    spaced(d, (80, 210), text_big, font("bold", 300), (215, 245, 255), 10)
    return img


def exit_sign():
    img = Image.new("RGB", (512, 256), (10, 170, 80))
    d = ImageDraw.Draw(img)
    d.rectangle([300, 40, 470, 216], outline=(240, 255, 245), width=12)
    d.polygon([(70, 128), (170, 60), (170, 100), (260, 100), (260, 156), (170, 156), (170, 196)],
              fill=(240, 255, 245))
    return img


if __name__ == "__main__":
    left_screen().save(os.path.join(OUT, "screen_left.png"))
    right_screen().save(os.path.join(OUT, "screen_right.png"))
    wall_sign("MENSCHLICHE MITARBEITER", "1").save(os.path.join(OUT, "sign_humans.png"))
    wall_sign("AUTOMATISIERUNGSGRAD", "99,98 %").save(os.path.join(OUT, "sign_auto.png"))
    exit_sign().save(os.path.join(OUT, "exit.png"))
    print("textures ok")


def server_wall(w=3900, h=1350, seed=7):
    """Emissionskarte der Serverwand: Racks in Etagen mit vielen kleinen Status-LEDs."""
    import numpy as np
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3), np.float32)
    rack_w, gap, tier_h = 60, 6, 225
    cols = [np.array(c, np.float32) for c in ((0.55, 0.9, 1.0), (0.85, 0.95, 1.0), (1.0, 0.55, 0.15))]
    for x0 in range(0, w, rack_w + gap):
        img[:, x0:x0 + rack_w] = 0.006
        for t in range(0, h, tier_h):
            img[t:t + 10, :] = 0.0
            for uy in range(t + 16, t + tier_h - 8, 9):
                busy = rng.random() < 0.6
                for k in range(3):
                    if rng.random() < (0.45 if busy else 0.08):
                        lx = x0 + 7 + k * 17 + int(rng.integers(0, 5))
                        c = cols[0] if rng.random() < 0.7 else (cols[1] if rng.random() < 0.85 else cols[2])
                        img[uy:uy + 3, lx:lx + 5] = c * rng.uniform(0.25, 1.0)
    img = (np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    return Image.fromarray(img)


if __name__ == "__main__":
    server_wall().save(os.path.join(OUT, "server_wall.png"))
    print("server wall ok")
