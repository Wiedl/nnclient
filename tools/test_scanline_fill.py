from pathlib import Path

import cv2
import numpy as np

from make_menu_char_anims import CHARS, build_character_mask, extract_sprite, trim_green_crate

ROOT = Path(r"D:\NNclient")
menu = cv2.imread(str(ROOT / "data" / "menu_background.png"))
play = cv2.imread(str(ROOT / "data" / "play_background.png"))


def collect_masks(bgr):
    masks = []
    sprites = []
    for char in CHARS:
        rgba, placed, mask = extract_sprite(bgr, char["box"], char["method"])
        if char["name"] == "green":
            rgba = trim_green_crate(rgba)
            mask = rgba[:, :, 3]
        masks.append((placed, mask))
        sprites.append((rgba, placed))
    return masks, sprites


def scanline_fill(bgr, mask):
    result = bgr.copy()
    h, w = mask.shape
    for y in range(h):
        row = mask[y] > 0
        if not row.any():
            continue
        x = 0
        while x < w:
            if not row[x]:
                x += 1
                continue
            x0 = x
            while x < w and row[x]:
                x += 1
            x1 = x
            left = x0 - 1
            right = x1
            left_ok = left >= 0
            right_ok = right < w
            if left_ok and right_ok:
                span = max(1, x1 - x0)
                for i, xx in enumerate(range(x0, x1)):
                    t = (i + 1) / (span + 1)
                    result[y, xx] = ((1.0 - t) * bgr[y, left] + t * bgr[y, right]).astype(np.uint8)
            elif left_ok:
                result[y, x0:x1] = bgr[y, left]
            elif right_ok:
                result[y, x0:x1] = bgr[y, right]
    seam = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)
    seam = cv2.bitwise_and(seam, cv2.bitwise_not(cv2.erode(mask, np.ones((3, 3), np.uint8), 1)))
    blur = cv2.GaussianBlur(result, (3, 3), 0)
    result[seam > 0] = blur[seam > 0]
    return result


masks, sprites = collect_masks(menu)
mask = build_character_mask(menu.shape, masks, 17)
# Extra coverage for leftovers seen in earlier cuts.
cv2.ellipse(mask, (292, 500), (28, 18), 0, 0, 360, 255, -1)
cv2.ellipse(mask, (1605, 1048), (36, 22), 0, 0, 360, 255, -1)
clean_menu = scanline_fill(menu, mask)
clean_play = scanline_fill(play, mask)
out = ROOT / "tools" / "chars"
cv2.imwrite(str(out / "scan_menu_clean.png"), clean_menu)
cv2.imwrite(str(out / "scan_play_clean.png"), clean_play)
cv2.imwrite(str(out / "scan_mask.png"), mask)
print("mask", int((mask > 0).sum()))
