import cv2
import numpy as np
from pathlib import Path

menu = cv2.imread(r"D:\NNclient\data\menu_background.png")
OUT = Path(r"D:\NNclient\tools\chars")
CHARS = [
    ("pink_bow", (48, 286, 168, 412)),
    ("blue", (236, 392, 348, 508)),
    ("purple", (430, 478, 528, 612)),
    ("yellow", (46, 678, 188, 812)),
    ("black", (478, 798, 586, 922)),
    ("white", (1718, 228, 1862, 368)),
    ("pink_right", (1562, 552, 1698, 688)),
    ("green", (1718, 758, 1848, 918)),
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


def largest_component(mask):
    num, labels, stats, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), 8)
    if num <= 1:
        return mask
    largest = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    return np.where(labels == largest, 255, 0).astype(np.uint8)


for name, box in CHARS:
    pad = 10
    h, w = menu.shape[:2]
    x0, y0, x1, y1 = box
    x0p, y0p = max(0, x0 - pad), max(0, y0 - pad)
    x1p, y1p = min(w, x1 + pad), min(h, y1 + pad)
    crop = menu[y0p:y1p, x0p:x1p].copy()
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    ch, cw = gray.shape
    cx = min(max((x0 + x1) // 2 - x0p, 0), cw - 1)
    cy = min(max((y0 + y1) // 2 - y0p, 0), ch - 1)

    dark = (gray < 100).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    connected = cv2.dilate(dark, kernel, 1)
    num, labels, stats, cents = cv2.connectedComponentsWithStats(connected, 8)
    chosen = int(labels[cy, cx])
    if chosen == 0:
        best, bestd = 0, 1e9
        for i in range(1, num):
            d = (cents[i][0] - cx) ** 2 + (cents[i][1] - cy) ** 2
            if d < bestd:
                bestd, best = d, i
        chosen = best
    sel = np.where(labels == chosen, 255, 0).astype(np.uint8)
    char_dark = cv2.bitwise_and(dark, sel)
    closed = cv2.morphologyEx(char_dark, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 2)
    closed = cv2.dilate(closed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), 1)

    flooded = closed.copy()
    ff_mask = np.zeros((ch + 2, cw + 2), np.uint8)
    for x in range(cw):
        if flooded[0, x] == 0:
            cv2.floodFill(flooded, ff_mask, (x, 0), 128)
        if flooded[ch - 1, x] == 0:
            cv2.floodFill(flooded, ff_mask, (x, ch - 1), 128)
    for y in range(ch):
        if flooded[y, 0] == 0:
            cv2.floodFill(flooded, ff_mask, (0, y), 128)
        if flooded[y, cw - 1] == 0:
            cv2.floodFill(flooded, ff_mask, (cw - 1, y), 128)
    filled = largest_component(np.where(flooded == 128, 0, 255).astype(np.uint8))

    method = "fill"
    if filled[cy, cx] == 0 or (filled > 0).sum() < 0.12 * filled.size:
        ys, xs = np.where(char_dark > 0)
        filled = np.zeros_like(gray)
        if len(xs) >= 3:
            pts = cv2.convexHull(np.stack([xs, ys], 1).astype(np.int32))
            cv2.fillConvexPoly(filled, pts, 255)
        method = "hull"

    filled = cv2.dilate(filled, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), 1)
    filled = cv2.GaussianBlur(filled, (3, 3), 0)
    rgba = cv2.cvtColor(crop, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = filled
    cv2.imwrite(str(OUT / f"{name}_fill3_mag.png"), mag(rgba))
    print(name, method, "opaque", int((filled > 20).sum()), "center_filled", int(filled[cy, cx]))
