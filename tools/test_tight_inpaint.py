from pathlib import Path

import cv2
import numpy as np

from make_menu_char_anims import CHARS, extract_sprite, trim_green_crate

ROOT = Path(r"D:\NNclient")
menu = cv2.imread(str(ROOT / "data" / "menu_background.png"))
play = cv2.imread(str(ROOT / "data" / "play_background.png"))
out = ROOT / "tools" / "chars"

mask = np.zeros(menu.shape[:2], np.uint8)
overlay = menu.copy()
for char in CHARS:
    rgba, placed, local = extract_sprite(menu, char["box"], char["method"])
    if char["name"] == "green":
        rgba = trim_green_crate(rgba)
        local = rgba[:, :, 3]
    x0, y0, x1, y1 = placed
    mask[y0:y1, x0:x1] = np.maximum(mask[y0:y1, x0:x1], (local > 20).astype(np.uint8) * 255)

# Extra leftover coverage from earlier cuts.
cv2.ellipse(mask, (292, 502), (22, 16), 0, 0, 360, 255, -1)
cv2.ellipse(mask, (478, 600), (28, 22), 0, 0, 360, 255, -1)
cv2.ellipse(mask, (1608, 1046), (40, 24), 0, 0, 360, 255, -1)
mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)), 1)

overlay[mask > 0] = (0.35 * overlay[mask > 0] + np.array([0, 0, 180])).astype(np.uint8)
cv2.imwrite(str(out / "tight_overlay.png"), overlay)
clean_menu = cv2.inpaint(menu, mask, 4, cv2.INPAINT_TELEA)
clean_play = cv2.inpaint(play, mask, 4, cv2.INPAINT_TELEA)
cv2.imwrite(str(out / "tight_menu_clean.png"), clean_menu)
cv2.imwrite(str(out / "tight_play_clean.png"), clean_play)
print("mask", int((mask > 0).sum()))
