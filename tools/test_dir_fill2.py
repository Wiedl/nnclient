from pathlib import Path

import cv2
import numpy as np

from make_menu_char_anims import CHARS, extract_sprite, trim_green_crate
from test_dir_fill import DIRS, fill_one

ROOT = Path(r"D:\NNclient")
menu = cv2.imread(str(ROOT / "data" / "menu_background.png"))
play = cv2.imread(str(ROOT / "data" / "play_background.png"))
out = ROOT / "tools" / "chars"


def solidify(mask):
    mask = (mask > 20).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)), 2)
    flood = mask.copy()
    ff = np.zeros((mask.shape[0] + 2, mask.shape[1] + 2), np.uint8)
    cv2.floodFill(flood, ff, (0, 0), 128)
    mask = np.where(flood == 128, mask, 255).astype(np.uint8)
    return mask


items = []
full = np.zeros(menu.shape[:2], np.uint8)
for char in CHARS:
    rgba, placed, local = extract_sprite(menu, char["box"], char["method"])
    if char["name"] == "green":
        rgba = trim_green_crate(rgba)
        local = rgba[:, :, 3]
    x0, y0, x1, y1 = placed
    m = np.zeros(menu.shape[:2], np.uint8)
    local_mask = solidify(local)
    m[y0:y1, x0:x1] = local_mask
    if char["name"] == "blue":
        cv2.ellipse(m, (292, 504), (26, 18), 0, 0, 360, 255, -1)
    if char["name"] == "purple":
        cv2.ellipse(m, (478, 604), (30, 24), 0, 0, 360, 255, -1)
    if char["name"] == "yellow":
        cv2.ellipse(m, (118, 760), (50, 42), 0, 0, 360, 255, -1)
    if char["name"] == "gray":
        cv2.ellipse(m, (1570, 1048), (70, 28), 0, 0, 360, 255, -1)
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)), 1)
    items.append((char["name"], m))
    full = np.maximum(full, m)

overlay = menu.copy()
overlay[full > 0] = (0.4 * overlay[full > 0] + np.array([0, 0, 170])).astype(np.uint8)
cv2.imwrite(str(out / "dir2_overlay.png"), overlay)

clean_menu = menu.copy()
clean_play = play.copy()
occ_m = full.copy()
occ_p = full.copy()
for name, mask in items:
    clean_menu = fill_one(clean_menu, mask, occ_m, DIRS[name])
    clean_play = fill_one(clean_play, mask, occ_p, DIRS[name])
    occ_m[mask > 0] = 0
    occ_p[mask > 0] = 0

seam = cv2.dilate(full, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)
seam = cv2.bitwise_and(seam, cv2.bitwise_not(cv2.erode(full, np.ones((3, 3), np.uint8), 1)))
for img in (clean_menu, clean_play):
    blur = cv2.GaussianBlur(img, (3, 3), 0)
    img[seam > 0] = blur[seam > 0]

cv2.imwrite(str(out / "dir2_menu_clean.png"), clean_menu)
cv2.imwrite(str(out / "dir2_play_clean.png"), clean_play)
print("mask", int((full > 0).sum()))
