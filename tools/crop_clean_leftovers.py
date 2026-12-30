from pathlib import Path

import cv2

clean = cv2.imread(r"D:\NNclient\data\menu_background_clean.png")
out = Path(r"D:\NNclient\tools\chars")
crops = {
    "c_pink": (0, 240, 280, 460),
    "c_blue": (180, 340, 420, 560),
    "c_purple": (360, 430, 620, 680),
    "c_yellow": (0, 620, 280, 860),
    "c_black": (400, 740, 680, 980),
    "c_white": (1640, 180, 1920, 420),
    "c_pink_right": (1480, 500, 1780, 740),
    "c_green": (1640, 700, 1920, 980),
    "c_gray": (1400, 920, 1760, 1080),
}
for name, (x0, y0, x1, y1) in crops.items():
    cv2.imwrite(str(out / f"{name}.png"), clean[y0:y1, x0:x1])
print("ok")
