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


def wall_sign(text_top, text_big, w=2400, h=600):
    img = Image.new("RGB", (w, h), (2, 4, 7))
    d = ImageDraw.Draw(img)
    spaced(d, (90, 70), text_top, font("med", 92), (150, 175, 190), 14)
    spaced(d, (80, 210), text_big, font("bold", 300), (215, 245, 255), 10)
    return img


def eu_flag(w_px):
    """Europaflagge nach offizieller Geometrie (Kreisradius = 1/3 Hoehe, Sternradius = 1/18 Hoehe)."""
    import math as m
    h_px = int(w_px * 2 / 3)
    img = Image.new("RGB", (w_px, h_px), (0, 51, 153))
    d = ImageDraw.Draw(img)
    cx, cy, R, r = w_px / 2, h_px / 2, h_px / 3, h_px / 18
    for k in range(12):
        a = m.radians(90 - 30 * k)
        sx, sy = cx + R * m.cos(a), cy - R * m.sin(a)
        pts = []
        for j in range(10):
            rr = r if j % 2 == 0 else r * 0.382
            b = m.radians(90 + 36 * j)
            pts.append((sx + rr * m.cos(b), sy - rr * m.sin(b)))
        d.polygon(pts, fill=(255, 204, 0))
    return img


def eu_sign(w=2400, h=600):
    img = Image.new("RGB", (w, h), (2, 4, 7))
    flag = eu_flag(630)
    img.paste(flag, (80, (h - flag.size[1]) // 2))
    d = ImageDraw.Draw(img)
    spaced(d, (790, 92), "KI-VERORDNUNG (EU) · ART. 14", font("med", 78), (150, 175, 190), 10)
    spaced(d, (780, 210), "KONFORM", font("bold", 270), (215, 245, 255), 10)
    return img


def exit_sign():
    img = Image.new("RGB", (512, 256), (10, 170, 80))
    d = ImageDraw.Draw(img)
    d.rectangle([300, 40, 470, 216], outline=(240, 255, 245), width=12)
    d.polygon([(70, 128), (170, 60), (170, 100), (260, 100), (260, 156), (170, 156), (170, 196)],
              fill=(240, 255, 245))
    return img



# ---------------------------------------------------------------------------
# Realistische Bildschirminhalte: Tabellenkalkulation + E-Mail-Postfach (hell)
# ---------------------------------------------------------------------------
LIB = "/usr/share/fonts/truetype/liberation/"
CAR = "/usr/share/fonts/truetype/crosextra/"


def ui(size, bold=False):
    return ImageFont.truetype(LIB + ("LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"), size)


def cell(size, bold=False):
    return ImageFont.truetype(CAR + ("Carlito-Bold.ttf" if bold else "Carlito-Regular.ttf"), size)


def window_chrome(d, w, title):
    d.rectangle([0, 0, w, 34], fill=(238, 238, 238))
    tw = d.textlength(title, font=ui(16))
    d.text(((w - tw) / 2, 8), title, font=ui(16), fill=(70, 70, 70))
    for i, g in enumerate(("–", "□", "×")):
        d.text((w - 130 + i * 44, 6), g, font=ui(18), fill=(80, 80, 80))


def cursor(d, x, y, s=1.35):
    """Standard-Mauszeiger (Pfeil), Spitze bei (x, y)."""
    pts = [(0, 0), (0, 21), (5, 16), (9, 25), (12, 24), (8, 15), (15, 15)]
    poly = [(x + px * s, y + py * s) for px, py in pts]
    d.polygon(poly, fill=(255, 255, 255), outline=(0, 0, 0))
    d.line(poly + [poly[0]], fill=(0, 0, 0), width=2)


def approval_bar(d, w, y0, accent):
    """Gelbe Hinweisleiste wie in Office-Programmen."""
    h = 54
    d.rectangle([0, y0, w, y0 + h], fill=(255, 243, 205))
    d.line([(0, y0 + h), (w, y0 + h)], fill=(226, 200, 128), width=2)
    d.ellipse([18, y0 + 14, 44, y0 + 40], outline=(150, 112, 20), width=3)
    d.text((28, y0 + 15), "i", font=ui(18, True), fill=(150, 112, 20))
    x = 60
    d.text((x, y0 + 16), "KI-Vorschläge", font=ui(19, True), fill=(40, 40, 40))
    x += d.textlength("KI-Vorschläge", font=ui(19, True)) + 10
    msg = "28 Stellenänderungen warten auf Ihre Freigabe."
    d.text((x, y0 + 16), msg, font=ui(19), fill=(40, 40, 40))
    x += d.textlength(msg, font=ui(19)) + 26
    label = "Alle genehmigen"
    bw = d.textlength(label, font=ui(19, True)) + 40
    hover = tuple(int(c * 0.82) for c in accent)
    d.rounded_rectangle([x, y0 + 9, x + bw, y0 + 45], radius=4, fill=hover)
    d.text((x + 20, y0 + 16), label, font=ui(19, True), fill=(255, 255, 255))
    bx0, bx1 = x, x + bw
    x += bw + 14
    label2 = "Einzeln prüfen"
    bw2 = d.textlength(label2, font=ui(19)) + 36
    d.rounded_rectangle([x, y0 + 9, x + bw2, y0 + 45], radius=4, fill=(255, 255, 255), outline=(190, 190, 190))
    d.text((x + 18, y0 + 16), label2, font=ui(19), fill=(60, 60, 60))
    cursor(d, bx1 - 16, y0 + 25)
    return h


def spreadsheet(approve=False):
    import random as _r
    rnd = _r.Random(40)
    w, h = 1600, 960
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)
    window_chrome(d, w, "Personalplanung_2040.xlsx")
    accent = (44, 104, 168)
    # Menue-Reiter
    d.rectangle([0, 34, w, 64], fill=(246, 246, 246))
    x = 18
    for i, t in enumerate(("Datei", "Start", "Einfügen", "Seitenlayout", "Formeln", "Daten", "Überprüfen", "Ansicht")):
        d.text((x, 40), t, font=ui(16), fill=(50, 50, 50))
        tw = d.textlength(t, font=ui(16))
        if i == 1:
            d.rectangle([x, 60, x + tw, 63], fill=accent)
        x += tw + 30
    # Symbolleiste
    d.rectangle([0, 64, w, 134], fill=(250, 250, 250))
    d.line([(0, 134), (w, 134)], fill=(220, 220, 220))
    d.rectangle([20, 76, 190, 100], outline=(190, 190, 190), fill=(255, 255, 255))
    d.text((28, 79), "Carlito", font=ui(15), fill=(40, 40, 40))
    d.rectangle([198, 76, 244, 100], outline=(190, 190, 190), fill=(255, 255, 255))
    d.text((208, 79), "11", font=ui(15), fill=(40, 40, 40))
    for i, (t, f) in enumerate((("F", ui(17, True)), ("K", ui(17)), ("U", ui(17)))):
        d.text((26 + i * 34, 106), t, font=f, fill=(40, 40, 40))
    gx = 280
    for grp in (4, 3, 5, 3, 4):
        for k in range(grp):
            shade = rnd.choice(((120, 120, 120), (150, 150, 150), (90, 120, 160)))
            d.rounded_rectangle([gx, 82, gx + 26, 108], radius=3, outline=shade, width=2)
            d.line([(gx + 6, 95), (gx + 20, 95)], fill=shade, width=2)
            gx += 36
        d.line([(gx + 4, 74), (gx + 4, 124)], fill=(215, 215, 215))
        gx += 22
    off = 0
    if approve:
        off = approval_bar(d, w, 135, accent) + 2
    # Bearbeitungsleiste
    d.rectangle([0, 138 + off, w, 168 + off], fill=(255, 255, 255))
    d.rectangle([8, 141 + off, 98, 165 + off], outline=(200, 200, 200))
    d.text((18, 144 + off), "E14", font=ui(15), fill=(40, 40, 40))
    d.text((116, 143 + off), "fx", font=ui(16, True), fill=(110, 110, 110))
    d.line([(108, 141 + off), (108, 165 + off)], fill=(210, 210, 210))
    d.text((150, 144 + off), "=D14/C14-1", font=ui(15), fill=(40, 40, 40))
    d.line([(0, 170 + off), (w, 170 + off)], fill=(210, 210, 210))
    # Raster
    top, rh, rhw = 172 + off, 25, 48
    cols = [("Standort", 150), ("Abteilung", 175), ("Stellen 2030", 120), ("Stellen 2040", 120),
            ("Veränderung", 120), ("Status", 150)] + [("", 112)] * 8
    letters = "ABCDEFGHIJKLMNOP"
    d.rectangle([0, top, w, top + rh], fill=(242, 242, 242))
    x = rhw
    colx = []
    for i, (_, cw) in enumerate(cols):
        colx.append(x)
        if x > w:
            break
        lw = d.textlength(letters[i], font=ui(14))
        hl = i == 4
        if hl:
            d.rectangle([x, top, x + cw, top + rh], fill=(214, 226, 240))
        d.text((x + (cw - lw) / 2, top + 5), letters[i], font=ui(14), fill=(80, 80, 80))
        d.line([(x, top), (x, 908)], fill=(222, 222, 222))
        x += cw
    staedte = ["Hamburg", "Köln", "Leipzig", "München", "Dortmund", "Bremen", "Stuttgart", "Nürnberg",
               "Hannover", "Dresden", "Duisburg", "Mannheim", "Kassel", "Erfurt", "Kiel", "Augsburg",
               "Rostock", "Münster", "Bonn", "Freiburg", "Ulm", "Mainz", "Regensburg", "Wolfsburg", "Jena", "Halle", "Trier"]
    abt = ["Logistik", "Buchhaltung", "Kundenservice", "Personal", "Einkauf", "Vertrieb", "IT-Support", "Disposition",
           "Lager", "Controlling"]
    rows = []
    for i in range(29):
        c = rnd.randint(24, 380)
        dd = 0 if rnd.random() < 0.7 else rnd.randint(1, 6)
        st = "automatisiert" if dd == 0 else ("in Prüfung" if rnd.random() < 0.5 else "Restbetrieb")
        rows.append((staedte[i % len(staedte)], rnd.choice(abt), c, dd, round((dd / c - 1) * 100), st))
    y = top + rh
    for r in range(30):
        if y + rh > 908:
            break
        hl = r == 13
        d.rectangle([0, y, rhw, y + rh], fill=(214, 226, 240) if hl else (242, 242, 242))
        num = str(r + 1)
        nw = d.textlength(num, font=ui(14))
        d.text((rhw - nw - 8, y + 5), num, font=ui(14), fill=(80, 80, 80))
        d.line([(0, y + rh), (w, y + rh)], fill=(222, 222, 222))
        if r == 0:
            d.rectangle([rhw + 1, y + 1, colx[6] - 1, y + rh - 1], fill=(222, 232, 243))
            for i in range(6):
                d.text((colx[i] + 6, y + 3), cols[i][0], font=cell(17, True), fill=(30, 30, 30))
        else:
            vals = rows[r - 1]
            texts = [vals[0], vals[1], str(vals[2]), str(vals[3]), f"{vals[4]} %".replace("-", "−"), vals[5]]
            for i, t in enumerate(texts):
                f = cell(17)
                col = (30, 30, 30) if i != 5 else (110, 110, 110)
                if i == 4:
                    col = (192, 40, 40)
                if i in (2, 3, 4):
                    tw = d.textlength(t, font=f)
                    d.text((colx[i] + cols[i][1] - tw - 8, y + 3), t, font=f, fill=col)
                else:
                    d.text((colx[i] + 6, y + 3), t, font=f, fill=col)
        y += rh
    # markierte Zelle E14
    sy = top + rh * 14
    d.rectangle([colx[4] - 1, sy - 1, colx[4] + cols[4][1] + 1, sy + rh + 1], outline=accent, width=3)
    d.rectangle([colx[4] + cols[4][1] - 3, sy + rh - 3, colx[4] + cols[4][1] + 3, sy + rh + 3], fill=accent)
    # Tabellenreiter + Statusleiste
    d.rectangle([0, 908, w, 934], fill=(240, 240, 240))
    x = 60
    for i, t in enumerate(("Übersicht", "Standorte", "Planung 2040")):
        tw = d.textlength(t, font=ui(15))
        if i == 1:
            d.rectangle([x - 10, 908, x + tw + 10, 934], fill=(255, 255, 255))
            d.rectangle([x - 10, 931, x + tw + 10, 934], fill=accent)
        d.text((x, 913), t, font=ui(15), fill=(50, 50, 50))
        x += tw + 34
    d.text((x, 911), "+", font=ui(18), fill=(90, 90, 90))
    d.rectangle([0, 934, w, h], fill=(246, 246, 246))
    d.text((16, 940), "Bereit", font=ui(14), fill=(80, 80, 80))
    d.text((1120, 940), "Mittelwert: −97 %     Anzahl: 28", font=ui(14), fill=(80, 80, 80))
    d.text((1480, 940), "100 %", font=ui(14), fill=(80, 80, 80))
    return img


def wrap(d, text, font, width):
    lines, cur = [], ""
    for word in text.split(" "):
        test = (cur + " " + word).strip()
        if d.textlength(test, font=font) <= width:
            cur = test
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def mail():
    w, h = 1600, 960
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)
    window_chrome(d, w, "Posteingang – Mail")
    accent = (44, 104, 168)
    d.rectangle([0, 34, w, 84], fill=(246, 246, 246))
    d.rounded_rectangle([14, 44, 160, 76], radius=4, fill=accent)
    d.text((32, 51), "Neue E-Mail", font=ui(16, True), fill=(255, 255, 255))
    x = 190
    for t in ("Antworten", "Allen antworten", "Weiterleiten", "Löschen", "Archivieren"):
        d.text((x, 51), t, font=ui(16), fill=(50, 50, 50))
        x += d.textlength(t, font=ui(16)) + 36
    d.line([(0, 84), (w, 84)], fill=(220, 220, 220))
    # Ordnerleiste
    d.rectangle([0, 85, 230, h], fill=(244, 245, 247))
    y = 104
    d.text((20, y), "Favoriten", font=ui(15, True), fill=(90, 90, 90))
    y += 38
    for i, (t, n) in enumerate((("Posteingang", "3"), ("Gesendete Elemente", ""), ("Entwürfe", ""), ("Archiv", ""),
                                 ("Gelöschte Elemente", "412"), ("Junk-E-Mail", ""))):
        if i == 0:
            d.rectangle([0, y - 8, 230, y + 26], fill=(222, 232, 245))
            d.rectangle([0, y - 8, 4, y + 26], fill=accent)
        d.text((24, y), t, font=ui(16, i == 0), fill=(30, 30, 30))
        if n:
            d.text((200 - d.textlength(n, font=ui(15)), y + 1), n, font=ui(15, i == 0), fill=accent if i == 0 else (110, 110, 110))
        y += 44
    d.line([(230, 85), (230, h)], fill=(220, 220, 220))
    # Nachrichtenliste
    lx0, lx1 = 231, 780
    d.rounded_rectangle([lx0 + 16, 98, lx1 - 16, 128], radius=4, outline=(200, 200, 200))
    d.text((lx0 + 28, 104), "Suchen", font=ui(15), fill=(140, 140, 140))
    d.text((lx0 + 18, 142), "Fokussiert", font=ui(16, True), fill=(30, 30, 30))
    d.rectangle([lx0 + 18, 164, lx0 + 98, 166], fill=accent)
    d.text((lx0 + 120, 142), "Sonstige", font=ui(16), fill=(110, 110, 110))
    d.line([(lx0, 172), (lx1, 172)], fill=(225, 225, 225))
    msgs = [
        ("Einkaufs-Agent, Norda Logistik", "Angebot Lieferung Q2", "Bitte bis 17:00 bestätigen.", "14:06", True),
        ("KI-Assistent, Velmar GmbH", "Vertragsverlängerung", "Automatisch vorbereitet.", "13:58", True),
        ("Planungssystem, Kessler & Partner", "Terminbestätigung", "Keine Aktion nötig.", "13:41", True),
        ("Facility Management", "Kantine bleibt ab 01.12. geschlossen", "Liebe Mitarbeitende, aufgrund der stark gesunkenen …", "11:20", False),
        ("IT-Service", "Zugänge deaktiviert (412 Konten)", "Folgende Benutzerkonten wurden heute deaktiviert …", "Gestern", False),
        ("Teamkalender", "Abgesagt: Weihnachtsfeier 2040", "Diese Veranstaltung wurde vom Organisator abgesagt.", "Gestern", False),
        ("Jana Weber", "Mein letzter Tag", "Hallo zusammen, heute ist mein letzter Tag hier …", "Do", False),
        ("Personalabteilung", "Standort Süd: Umstellung abgeschlossen", "Die Umstellung auf den automatisierten Betrieb …", "Mi", False),
        ("Thomas Krüger", "Abschied", "Liebe Kolleginnen und Kollegen, nach 23 Jahren …", "Di", False),
    ]
    y = 173
    for i, (frm, subj, prev, t, unread) in enumerate(msgs):
        hgt = 84
        if i == 0:
            d.rectangle([lx0, y, lx1, y + hgt], fill=(222, 232, 245))
        if unread:
            d.rectangle([lx0, y, lx0 + 4, y + hgt], fill=accent)
        d.text((lx0 + 22, y + 10), frm, font=ui(17, unread), fill=(30, 30, 30))
        tw = d.textlength(t, font=ui(14))
        d.text((lx1 - 18 - tw, y + 12), t, font=ui(14), fill=accent if unread else (110, 110, 110))
        d.text((lx0 + 22, y + 34), subj, font=ui(16, unread), fill=accent if unread else (40, 40, 40))
        d.text((lx0 + 22, y + 57), prev, font=ui(14), fill=(120, 120, 120))
        d.line([(lx0 + 16, y + hgt), (lx1 - 16, y + hgt)], fill=(232, 232, 232))
        y += hgt
    d.line([(lx1, 85), (lx1, h)], fill=(220, 220, 220))
    # Lesebereich: geoeffnete Mail (die erste)
    rx = lx1 + 40
    d.text((rx, 108), "Angebot Lieferung Q2", font=ui(26, True), fill=(30, 30, 30))
    d.ellipse([rx, 162, rx + 52, 214], fill=(70, 108, 150))
    d.text((rx + 10, 175), "NL", font=ui(19, True), fill=(255, 255, 255))
    d.text((rx + 68, 164), "Einkaufs-Agent, Norda Logistik", font=ui(17, True), fill=(30, 30, 30))
    d.text((rx + 68, 190), "An: Sie", font=ui(15), fill=(110, 110, 110))
    d.text((w - 210, 166), "Mo 30.11.2040 14:06", font=ui(14), fill=(110, 110, 110))
    d.line([(rx, 236), (w - 40, 236)], fill=(225, 225, 225))
    y = 266
    for line in ("Sehr geehrter Herr Mitarbeiter,", "",
                 "unser System hat Ihr Angebot geprüft und bereits angenommen.",
                 "Bitte bestätigen Sie mit einem Klick."):
        if not line:
            y += 16
            continue
        d.text((rx, y), line, font=ui(19), fill=(40, 40, 40))
        y += 32
    y += 22
    label = "Bestätigen"
    bw = d.textlength(label, font=ui(19, True)) + 56
    d.rounded_rectangle([rx, y, rx + bw, y + 46], radius=4, fill=accent)
    d.text((rx + 28, y + 12), label, font=ui(19, True), fill=(255, 255, 255))
    y += 46 + 40
    d.line([(rx, y), (rx + 520, y)], fill=(225, 225, 225))
    y += 16
    for line in ("Diese Nachricht wurde automatisch von einer KI erstellt.", "Eine Antwort ist nicht erforderlich."):
        d.text((rx, y), line, font=ui(15), fill=(120, 120, 120))
        y += 24
    return img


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
    spreadsheet(approve=True).save(os.path.join(OUT, "screen_left.png"))
    mail().save(os.path.join(OUT, "screen_right.png"))
    wall_sign("MENSCHLICHE MITARBEITER", "1").save(os.path.join(OUT, "sign_humans.png"))
    wall_sign("AUTOMATISIERUNGSGRAD", "99,98 %").save(os.path.join(OUT, "sign_auto.png"))
    exit_sign().save(os.path.join(OUT, "exit.png"))
    eu_sign().save(os.path.join(OUT, "sign_eu.png"))
    server_wall().save(os.path.join(OUT, "server_wall.png"))
    print("textures ok")
