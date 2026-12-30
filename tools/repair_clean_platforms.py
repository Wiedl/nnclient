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


def platform_mask(bgr):
    b, g, r = cv2.split(bgr)
    g16 = g.astype(np.int16)
    b16 = b.astype(np.int16)
    r16 = r.astype(np.int16)
    return (
        (g > 88)
        & (b > 62)
        & (r < 195)
        & (g16 + 10 > r16)
        & (np.abs(g16 - b16) < 58)
        & (g16 > b16 - 18)
    )


def vine_mask(bgr):
    b, g, r = cv2.split(bgr)
    r16 = r.astype(np.int16)
    b16 = b.astype(np.int16)
    g16 = g.astype(np.int16)
    return (r > 68) & (b > 68) & (g < 125) & (r16 > g16 + 6) & (b16 + 8 > g16) & (np.abs(r16 - b16) < 55)


def crate_mask(bgr):
    b, g, r = cv2.split(bgr)
    return (r > 88) & (b > 88) & (g < 135) & (r.astype(np.int16) > g.astype(np.int16) + 6)


def character_mask(shape):
    mask = np.zeros(shape[:2], np.uint8)
    for name, (x, y, w, h) in PLACES.items():
        rgba = cv2.imread(str(DATA / f"menu_char_{name}.png"), cv2.IMREAD_UNCHANGED)
        local = (rgba[:, :, 3] > 20).astype(np.uint8) * 255
        mask[y : y + h, x : x + w] = np.maximum(mask[y : y + h, x : x + w], local)
    return cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)


def repair(original, clean):
    result = clean.copy()
    chars = character_mask(original.shape)
    scenery = platform_mask(original) | crate_mask(original)
    vine = vine_mask(original)
    vine_roi = np.zeros(original.shape[:2], bool)
    vine_roi[500:640, 350:560] = True
    scenery = scenery | (vine & vine_roi)

    # Restore original ground, crate and vine wherever the character body is absent.
    restore = scenery & (chars == 0)
    result[restore] = original[restore]

    # Notes above the yellow character.
    gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)
    notes = np.zeros(original.shape[:2], bool)
    notes[640:735, 8:108] = gray[640:735, 8:108] < 95
    notes = notes & (chars == 0)
    result[notes] = original[notes]
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for src, clean_name in (
        ("menu_background.png", "menu_background_clean.png"),
        ("play_background.png", "play_background_clean.png"),
    ):
        original = cv2.imread(str(DATA / src), cv2.IMREAD_COLOR)
        clean = cv2.imread(str(DATA / clean_name), cv2.IMREAD_COLOR)
        repaired = repair(original, clean)
        cv2.imwrite(str(DATA / clean_name), repaired)
        cv2.imwrite(str(OUT / clean_name.replace(".png", "_repaired.png")), repaired)
        print(clean_name, "changed", int(np.abs(repaired.astype(np.int16) - clean.astype(np.int16)).sum()))


if __name__ == "__main__":
    main()
