from pathlib import Path

import cv2
import numpy as np

from make_menu_char_anims import CHARS, extract_sprite, trim_green_crate

ROOT = Path(r"D:\NNclient")
menu = cv2.imread(str(ROOT / "data" / "menu_background.png"))
play = cv2.imread(str(ROOT / "data" / "play_background.png"))
out = ROOT / "tools" / "chars"

DIRS = {
    "pink_bow": [(1, 0), (0, -1), (-1, 0), (0, 1)],
    "blue": [(0, -1), (-1, 0), (1, 0), (0, 1)],
    "purple": [(0, -1), (-1, 0), (1, 0), (0, 1)],
    "yellow": [(1, 0), (0, -1), (-1, 0), (0, 1)],
    "black": [(1, 0), (0, -1), (-1, 0), (0, 1)],
    "white": [(-1, 0), (0, -1), (1, 0), (0, 1)],
    "pink_right": [(-1, 0), (0, -1), (1, 0), (0, 1)],
    "green": [(1, 0), (0, 1), (0, -1), (-1, 0)],
    "gray": [(1, 0), (-1, 0), (0, -1), (0, 1)],
}


def build_masks(bgr):
    items = []
    full = np.zeros(bgr.shape[:2], np.uint8)
    for char in CHARS:
        rgba, placed, local = extract_sprite(bgr, char["box"], char["method"])
        if char["name"] == "green":
            rgba = trim_green_crate(rgba)
            local = rgba[:, :, 3]
        x0, y0, x1, y1 = placed
        m = np.zeros(bgr.shape[:2], np.uint8)
        m[y0:y1, x0:x1] = (local > 20).astype(np.uint8) * 255
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)), 1)
        items.append((char["name"], m))
        full = np.maximum(full, m)
    return items, full


def fill_one(bgr, mask, occupied, directions):
    result = bgr.copy()
    h, w = mask.shape
    ys, xs = np.where(mask > 0)
    for y, x in zip(ys, xs):
        copied = False
        for dx, dy in directions:
            sx, sy = x, y
            for _ in range(220):
                sx += dx
                sy += dy
                if not (0 <= sx < w and 0 <= sy < h):
                    break
                if occupied[sy, sx] == 0:
                    result[y, x] = bgr[sy, sx]
                    copied = True
                    break
            if copied:
                break
    return result


items, full = build_masks(menu)
clean_menu = menu.copy()
clean_play = play.copy()
occupied_menu = full.copy()
occupied_play = full.copy()
for name, mask in items:
    clean_menu = fill_one(clean_menu, mask, occupied_menu, DIRS[name])
    clean_play = fill_one(clean_play, mask, occupied_play, DIRS[name])
    occupied_menu[mask > 0] = 0
    occupied_play[mask > 0] = 0

seam = cv2.dilate(full, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)
seam = cv2.bitwise_and(seam, cv2.bitwise_not(cv2.erode(full, np.ones((3, 3), np.uint8), 1)))
for img in (clean_menu, clean_play):
    blur = cv2.GaussianBlur(img, (3, 3), 0)
    img[seam > 0] = blur[seam > 0]

cv2.imwrite(str(out / "dir_menu_clean.png"), clean_menu)
cv2.imwrite(str(out / "dir_play_clean.png"), clean_play)
print("done")
