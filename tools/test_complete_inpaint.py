from pathlib import Path

import cv2
import numpy as np

from make_menu_char_anims import CHARS, extract_sprite, trim_green_crate

ROOT = Path(r"D:\NNclient")
menu = cv2.imread(str(ROOT / "data" / "menu_background.png"))
play = cv2.imread(str(ROOT / "data" / "play_background.png"))
out = ROOT / "tools" / "chars"


def complete_mask(bgr):
    h, w = bgr.shape[:2]
    full = np.zeros((h, w), np.uint8)
    for char in CHARS:
        rgba, placed, mask = extract_sprite(bgr, char["box"], char["method"])
        if char["name"] == "green":
            rgba = trim_green_crate(rgba)
            mask = rgba[:, :, 3]
        x0, y0, x1, y1 = placed
        local = np.zeros((y1 - y0, x1 - x0), np.uint8)
        local[mask > 20] = 255

        bx0, by0, bx1, by1 = char["box"]
        pad = 16
        cx0, cy0 = max(0, bx0 - pad), max(0, by0 - pad)
        cx1, cy1 = min(w, bx1 + pad), min(h, by1 + pad)
        crop = bgr[cy0:cy1, cx0:cx1]
        border = np.concatenate(
            [
                crop[0, :, :],
                crop[-1, :, :],
                crop[:, 0, :],
                crop[:, -1, :],
            ],
            axis=0,
        )
        # Keep crop pixels that are far from typical border/background colors.
        bg = np.median(border.astype(np.float32), axis=0)
        dist = np.linalg.norm(crop.astype(np.float32) - bg, axis=2)
        color_mask = (dist > 38).astype(np.uint8) * 255
        color_mask = cv2.morphologyEx(color_mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)), 2)
        color_mask = cv2.dilate(color_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)

        full[y0:y1, x0:x1] = np.maximum(full[y0:y1, x0:x1], local)
        full[cy0:cy1, cx0:cx1] = np.maximum(full[cy0:cy1, cx0:cx1], color_mask)

        if char["name"] == "green":
            roi = bgr[cy0:cy1, cx0:cx1]
            b, g, r = cv2.split(roi)
            crate = ((r > 90) & (b > 90) & (g < 130) & (r > g + 6)).astype(np.uint8) * 255
            crate = cv2.dilate(crate, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)), 1)
            full[cy0:cy1, cx0:cx1][crate > 0] = 0

    full = cv2.dilate(full, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)), 1)
    return full


def clean(bgr, mask):
    step1 = cv2.inpaint(bgr, mask, 5, cv2.INPAINT_TELEA)
    step2 = cv2.inpaint(step1, mask, 3, cv2.INPAINT_NS)
    return step2


mask = complete_mask(menu)
cv2.imwrite(str(out / "complete_mask.png"), mask)
overlay = menu.copy()
overlay[mask > 0] = (0, 0, 255)
cv2.imwrite(str(out / "complete_overlay.png"), overlay)
cv2.imwrite(str(out / "complete_menu_clean.png"), clean(menu, mask))
cv2.imwrite(str(out / "complete_play_clean.png"), clean(play, mask))
print("mask", int((mask > 0).sum()))
