"""
Filmische Nachbearbeitung des Cycles-Renders:
leichte Teal/Orange-Farbtrennung, sanfte S-Kurve, Vignette, feines Filmkorn.

    python post.py render.png final.png [--jpg final.jpg]
"""
import argparse

import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("dst")
ap.add_argument("--jpg", default="")
ap.add_argument("--grain", type=float, default=0.010)
ap.add_argument("--vignette", type=float, default=0.28)
A = ap.parse_args()

im = Image.open(A.src)
arr = np.asarray(im).astype(np.float32)
arr /= 65535.0 if arr.max() > 255 else 255.0
arr = arr[..., :3]
h, w, _ = arr.shape

lum = (arr @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]

# Split-Toning: Schatten kuehl (petrol), Lichter minimal warm
shadow_w = (1.0 - lum) ** 2.2
high_w = lum ** 2.0
arr = arr + shadow_w * np.array([-0.012, 0.004, 0.018], np.float32) + high_w * np.array([0.012, 0.004, -0.010], np.float32)

# sanfte S-Kurve um Mitteltoene
arr = np.clip(arr, 0, 1)
arr = arr + 0.10 * (arr - 0.5) * (1 - np.abs(2 * arr - 1))

# Vignette (elliptisch, weich)
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
nx = (xx - w / 2) / (w / 2)
ny = (yy - h / 2) / (h / 2)
r2 = (nx ** 2) * 0.75 + ny ** 2
vig = 1.0 - A.vignette * np.clip(r2 - 0.25, 0, None) ** 1.3
arr *= vig[..., None]

# Filmkorn (luminanzbasiert, in den Mitteltoenen am staerksten)
rng = np.random.default_rng(2040)
g = rng.normal(0, 1, (h, w)).astype(np.float32)
g = (g + np.roll(g, 1, 0) * 0.35 + np.roll(g, 1, 1) * 0.35) / 1.25   # etwas weicheres Korn
lum2 = (arr @ np.array([0.2126, 0.7152, 0.0722], np.float32))
arr += (A.grain * g * (0.35 + 0.65 * np.sqrt(np.clip(lum2, 0, 1)) * (1 - lum2 * 0.6)))[..., None]

out = np.clip(arr, 0, 1)
Image.fromarray((out * 65535 + 0.5).astype(np.uint16) if False else (out * 255 + 0.5).astype(np.uint8)).save(A.dst)
if A.jpg:
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(A.jpg, quality=95, subsampling=0)
print("fertig:", A.dst)
