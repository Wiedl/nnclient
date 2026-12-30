from pathlib import Path

import cv2
import numpy as np

ROOT = Path(r"D:\NNclient")
menu = cv2.imread(str(ROOT / "data" / "menu_background.png"))
play = cv2.imread(str(ROOT / "data" / "play_background.png"))
out = ROOT / "tools" / "chars"

# Full character coverage boxes and preferred source offsets (dx, dy).
FILLS = [
    {"name": "pink_bow", "box": (36, 278, 178, 422), "offsets": [(95, 0), (120, 8), (70, 18), (0, -50)]},
    {"name": "blue", "box": (228, 386, 356, 522), "offsets": [(-70, 0), (80, -30), (0, -55), (90, 0)]},
    {"name": "purple", "box": (418, 468, 542, 628), "offsets": [(0, -70), (-80, -20), (70, 10), (0, 80)]},
    {"name": "yellow", "box": (38, 668, 196, 822), "offsets": [(110, 0), (130, 10), (0, -40), (-30, 20)]},
    {"name": "black", "box": (468, 790, 598, 932), "offsets": [(90, 0), (110, 8), (0, -45), (-70, 0)]},
    {"name": "white", "box": (1708, 218, 1872, 378), "offsets": [(-100, 0), (-120, 8), (0, -40), (40, 20)]},
    {"name": "pink_right", "box": (1554, 544, 1706, 696), "offsets": [(-90, 0), (-110, 10), (80, 0), (0, -40)]},
    {"name": "green", "box": (1712, 748, 1862, 922), "offsets": [(0, 40), (70, 20), (-40, 50), (0, -30)]},
    {"name": "gray", "box": (1488, 978, 1662, 1080), "offsets": [(90, 0), (-80, 0), (0, -30), (110, -8)]},
]


def offset_fill(bgr, fills):
    h, w = bgr.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    for item in fills:
        x0, y0, x1, y1 = item["box"]
        mask[y0:y1, x0:x1] = 255
        if item["name"] == "green":
            roi = bgr[y0:y1, x0:x1]
            b, g, r = cv2.split(roi)
            crate = ((r > 90) & (b > 90) & (g < 130) & (r > g + 6)).astype(np.uint8) * 255
            crate = cv2.dilate(crate, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)
            mask[y0:y1, x0:x1][crate > 0] = 0

    result = bgr.copy()
    occupied = mask.copy()
    for item in fills:
        x0, y0, x1, y1 = item["box"]
        for y in range(y0, y1):
            for x in range(x0, x1):
                if mask[y, x] == 0:
                    continue
                filled = False
                for dx, dy in item["offsets"]:
                    sx, sy = x + dx, y + dy
                    if 0 <= sx < w and 0 <= sy < h and occupied[sy, sx] == 0:
                        result[y, x] = bgr[sy, sx]
                        filled = True
                        break
                if not filled:
                    result[y, x] = bgr[min(h - 1, y + 1), x]
        occupied[y0:y1, x0:x1] = 0

    seam = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)
    seam = cv2.bitwise_and(seam, cv2.bitwise_not(cv2.erode(mask, np.ones((3, 3), np.uint8), 1)))
    blur = cv2.GaussianBlur(result, (3, 3), 0)
    result[seam > 0] = blur[seam > 0]
    return result, mask


clean_menu, mask = offset_fill(menu, FILLS)
clean_play, _ = offset_fill(play, FILLS)
cv2.imwrite(str(out / "off_menu_clean.png"), clean_menu)
cv2.imwrite(str(out / "off_play_clean.png"), clean_play)
cv2.imwrite(str(out / "off_mask.png"), mask)
print("done")
