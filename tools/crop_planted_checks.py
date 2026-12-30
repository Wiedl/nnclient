from pathlib import Path

import cv2
import numpy as np

ROOT = Path(r"D:\NNclient")
OUT = ROOT / "tools" / "chars"
orig = cv2.imread(str(ROOT / "data" / "menu_background.png"))
planted = cv2.imread(str(OUT / "menu_planted_preview.png"))
clean = cv2.imread(str(ROOT / "data" / "menu_background_clean.png"))
front = cv2.imread(str(ROOT / "data" / "menu_background_front.png"), cv2.IMREAD_UNCHANGED)

crops = {
    "pink": (20, 260, 200, 440),
    "blue": (200, 360, 380, 540),
    "purple": (340, 450, 560, 650),
    "yellow": (10, 640, 220, 840),
    "black": (440, 760, 620, 950),
    "white": (1680, 200, 1900, 400),
    "pink_right": (1520, 520, 1740, 720),
    "green": (1620, 730, 1920, 960),
    "gray": (1420, 950, 1700, 1080),
}

for name, (x0, y0, x1, y1) in crops.items():
    a = orig[y0:y1, x0:x1]
    b = planted[y0:y1, x0:x1]
    c = clean[y0:y1, x0:x1]
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).mean()
    pair = np.concatenate([a, b, c], axis=1)
    cv2.imwrite(str(OUT / f"check_{name}.png"), pair)
    print(name, "diff", float(d))

vine = front[500:630, 350:560]
cv2.imwrite(str(OUT / "front_vine_alpha.png"), vine[:, :, 3])
print("vine alpha mean", float(vine[:, :, 3].mean()))
