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
FILL_DIRS = {
    "pink_bow": [(1, 0), (-1, 0), (0, -1)],
    "blue": [(0, -1), (-1, 0), (1, 0)],
    "purple": [(0, -1), (-1, 0), (1, 0)],
    "yellow": [(1, 0), (-1, 0), (0, -1)],
    "black": [(1, 0), (-1, 0), (0, -1)],
    "white": [(-1, 0), (1, 0), (0, -1)],
    "pink_right": [(-1, 0), (1, 0), (0, -1)],
    "green": [(1, 0), (-1, 0), (0, -1)],
    "gray": [(1, 0), (-1, 0), (0, -1)],
}
# Restore original ground below these contact lines after the character fill.
GROUND_Y = {
    "pink_bow": 398,
    "blue": 488,
    "yellow": 788,
    "black": 888,
    "white": 338,
    "pink_right": 658,
    "green": 858,
    "gray": 1032,
}


def fill_mask_directional(bgr, mask, occupied, directions):
    result = bgr.copy()
    h, w = mask.shape
    ys, xs = np.where(mask > 0)
    for y, x in zip(ys, xs):
        copied = False
        for dx, dy in directions:
            sx, sy = int(x), int(y)
            for _ in range(260):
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


def crate_mask(bgr):
    b, g, r = cv2.split(bgr)
    return (r > 88) & (b > 88) & (g < 135) & (r.astype(np.int16) > g.astype(np.int16) + 6)


def vine_mask(bgr):
    b, g, r = cv2.split(bgr)
    r16 = r.astype(np.int16)
    b16 = b.astype(np.int16)
    g16 = g.astype(np.int16)
    return (r > 68) & (b > 68) & (g < 125) & (r16 > g16 + 6) & (b16 + 8 > g16) & (np.abs(r16 - b16) < 55)


def rebuild(bgr):
    masks = []
    full = np.zeros(bgr.shape[:2], np.uint8)
    crate = crate_mask(bgr)
    for name, (x, y, w, h) in PLACES.items():
        rgba = cv2.imread(str(DATA / f"menu_char_{name}.png"), cv2.IMREAD_UNCHANGED)
        local = np.zeros(bgr.shape[:2], np.uint8)
        local[y : y + h, x : x + w] = (rgba[:, :, 3] > 24).astype(np.uint8) * 255
        local = cv2.dilate(local, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)), 1)
        if name in GROUND_Y:
            local[GROUND_Y[name] :, :] = 0
        if name == "green":
            local[crate] = 0
        if name == "purple":
            # Keep the hanging vine; only the body is removed.
            vine = vine_mask(bgr)
            body = np.zeros_like(local)
            cv2.ellipse(body, (478, 548), (52, 58), 0, 0, 360, 255, -1)
            cv2.ellipse(body, (458, 598), (18, 24), 0, 0, 360, 255, -1)
            cv2.ellipse(body, (500, 600), (18, 24), 0, 0, 360, 255, -1)
            local = cv2.bitwise_and(local, body)
            local[vine & (body == 0)] = 0
        masks.append((name, local))
        full = np.maximum(full, local)

    result = bgr.copy()
    occupied = full.copy()
    for name, mask in masks:
        result = fill_mask_directional(result, mask, occupied, FILL_DIRS[name])
        occupied[mask > 0] = 0

    for name, ground_y in GROUND_Y.items():
        x, y, w, h = PLACES[name]
        x0 = max(0, x - 16)
        x1 = min(bgr.shape[1], x + w + 16)
        y1 = min(bgr.shape[0], ground_y + 42)
        result[ground_y:y1, x0:x1] = bgr[ground_y:y1, x0:x1]

    crate_roi = np.zeros(bgr.shape[:2], bool)
    crate_roi[750:940, 1630:1770] = crate[750:940, 1630:1770]
    result[crate_roi] = bgr[crate_roi]

    vine = vine_mask(bgr)
    vine_roi = np.zeros(bgr.shape[:2], bool)
    vine_roi[500:640, 350:560] = vine[500:640, 350:560]
    body = np.zeros(bgr.shape[:2], np.uint8)
    cv2.ellipse(body, (478, 548), (48, 54), 0, 0, 360, 255, -1)
    vine_roi[body > 0] = False
    result[vine_roi] = bgr[vine_roi]

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    notes = np.zeros(bgr.shape[:2], np.uint8)
    notes[640:735, 8:108] = (gray[640:735, 8:108] < 95).astype(np.uint8) * 255
    yellow = cv2.imread(str(DATA / "menu_char_yellow.png"), cv2.IMREAD_UNCHANGED)
    yx, yy, yw, yh = PLACES["yellow"]
    notes[yy : yy + yh, yx : yx + yw][yellow[:, :, 3] > 24] = 0
    result[notes > 0] = bgr[notes > 0]
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for src, dst in (
        ("menu_background.png", "menu_background_clean.png"),
        ("play_background.png", "play_background_clean.png"),
    ):
        original = cv2.imread(str(DATA / src), cv2.IMREAD_COLOR)
        clean = rebuild(original)
        cv2.imwrite(str(DATA / dst), clean)
        cv2.imwrite(str(OUT / dst.replace(".png", "_rebuilt.png")), clean)
        print(dst, "diff", float(np.abs(clean.astype(np.int16) - original.astype(np.int16)).mean()))


if __name__ == "__main__":
    main()
