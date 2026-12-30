from pathlib import Path

import cv2
import numpy as np

ROOT = Path(r"D:\NNclient")
DATA = ROOT / "data"
OUT = ROOT / "tools" / "chars"
PLACES = {
    "pink_bow": (38, 276, 140, 146),
    "blue": (226, 382, 132, 136),
    "purple": (420, 468, 118, 154),
    "yellow": (36, 668, 162, 154),
    "black": (468, 788, 128, 144),
    "white": (1708, 218, 164, 160),
    "pink_right": (1552, 542, 156, 156),
    "green": (1708, 748, 150, 180),
    "gray": (1458, 970, 202, 110),
}


def magenta(rgba):
    mag = np.zeros((rgba.shape[0], rgba.shape[1], 3), np.uint8)
    mag[:] = (255, 0, 255)
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    return (rgba[:, :, :3].astype(np.float32) * alpha + mag.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)


def paste(dst, rgba, x, y):
    h, w = rgba.shape[:2]
    roi = dst[y : y + h, x : x + w]
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    roi[:] = (rgba[:, :, :3].astype(np.float32) * alpha + roi.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    menu = cv2.imread(str(DATA / "menu_background_clean.png"), cv2.IMREAD_COLOR)
    play = cv2.imread(str(DATA / "play_background_clean.png"), cv2.IMREAD_COLOR)
    front_menu = cv2.imread(str(DATA / "menu_background_front.png"), cv2.IMREAD_UNCHANGED)
    front_play = cv2.imread(str(DATA / "play_background_front.png"), cv2.IMREAD_UNCHANGED)
    for name in PLACES:
        rgba = cv2.imread(str(DATA / f"menu_char_{name}.png"), cv2.IMREAD_UNCHANGED)
        cv2.imwrite(str(OUT / f"restored_{name}_mag.png"), magenta(rgba))
        x, y, w, h = PLACES[name]
        paste(menu, rgba, x, y)
        paste(play, rgba, x, y)
        print(name, rgba.shape, "opaque", int((rgba[:, :, 3] > 20).sum()))
    paste(menu, front_menu, 0, 0)
    paste(play, front_play, 0, 0)
    cv2.imwrite(str(OUT / "menu_planted_preview.png"), menu)
    cv2.imwrite(str(OUT / "play_planted_preview.png"), play)
    orig = cv2.imread(str(DATA / "menu_background.png"), cv2.IMREAD_COLOR)
    diff = np.abs(menu.astype(np.int16) - orig.astype(np.int16)).mean()
    print("menu rest diff", float(diff))


if __name__ == "__main__":
    main()
