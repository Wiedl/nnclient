import cv2
import numpy as np
from pathlib import Path

menu = cv2.imread(r"D:\NNclient\data\menu_background.png")
OUT = Path(r"D:\NNclient\tools\chars")
CHARS = [
    ("pink_bow", (48, 286, 168, 412)),
    ("blue", (236, 392, 348, 508)),
    ("purple", (418, 478, 528, 612)),
    ("yellow", (46, 678, 188, 812)),
    ("black", (478, 798, 586, 922)),
    ("white", (1718, 228, 1862, 368)),
    ("pink_right", (1562, 552, 1698, 688)),
    ("green", (1692, 758, 1848, 922)),
    ("gray", (1496, 986, 1648, 1080)),
]


def mag(rgba):
    out = np.zeros_like(rgba)
    out[:, :, 0] = 255
    out[:, :, 2] = 255
    out[:, :, 3] = 255
    a = rgba[:, :, 3:4].astype(np.float32) / 255
    out[:, :, :3] = (rgba[:, :, :3] * a + out[:, :, :3] * (1 - a)).astype(np.uint8)
    return out


for name, box in CHARS:
    pad = 12
    h, w = menu.shape[:2]
    x0, y0, x1, y1 = box
    x0p, y0p = max(0, x0 - pad), max(0, y0 - pad)
    x1p, y1p = min(w, x1 + pad), min(h, y1 + pad)
    crop = menu[y0p:y1p, x0p:x1p].copy()
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    ch, cw = gray.shape
    cx, cy = (x0 + x1) // 2 - x0p, (y0 + y1) // 2 - y0p
    cy = min(max(cy, 0), ch - 1)
    cx = min(max(cx, 0), cw - 1)

    dark = (gray < 100).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    connected = cv2.dilate(dark, kernel, 1)
    num, labels, stats, cents = cv2.connectedComponentsWithStats(connected, 8)
    chosen = labels[cy, cx]
    if chosen == 0:
        best, bestd = 0, 1e9
        for i in range(1, num):
            d = (cents[i][0] - cx) ** 2 + (cents[i][1] - cy) ** 2
            if d < bestd:
                bestd, best = d, i
        chosen = best
    sel = np.where(labels == chosen, 255, 0).astype(np.uint8)
    char_dark = cv2.bitwise_and(dark, sel)
    ys, xs = np.where(char_dark > 0)
    hull = np.zeros_like(gray)
    if len(xs) >= 3:
        pts = cv2.convexHull(np.stack([xs, ys], 1).astype(np.int32))
        cv2.fillConvexPoly(hull, pts, 255)
    hull = cv2.dilate(hull, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), 1)
    hull = cv2.GaussianBlur(hull, (3, 3), 0)
    rgba = cv2.cvtColor(crop, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = hull
    cv2.imwrite(str(OUT / f"{name}_hull2_mag.png"), mag(rgba))
    print(name, "chosen", int(chosen), "opaque", int((hull > 20).sum()), "center", cx, cy, "label_at_center", int(labels[cy, cx]))
