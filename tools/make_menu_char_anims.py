from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(r"D:\NNclient")
SRC = ROOT / "data" / "menu_background.png"
PLAY = ROOT / "data" / "play_background.png"
OUT = ROOT / "tools" / "chars"
DATA = ROOT / "data"

CHARS = [
    {"name": "pink_bow", "box": (48, 286, 168, 412), "method": "hull"},
    {"name": "blue", "box": (236, 392, 348, 508), "method": "hull"},
    {"name": "purple", "box": (430, 478, 528, 612), "method": "fill"},
    {"name": "yellow", "box": (46, 678, 188, 812), "method": "fill"},
    {"name": "black", "box": (478, 798, 586, 922), "method": "fill"},
    {"name": "white", "box": (1718, 228, 1862, 368), "method": "fill"},
    {"name": "pink_right", "box": (1562, 552, 1698, 688), "method": "fill"},
    {"name": "green", "box": (1718, 758, 1848, 918), "method": "fill"},
    {"name": "gray", "box": (1468, 980, 1650, 1080), "method": "hull"},
]


def largest_component(mask):
    num, labels, stats, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), 8)
    if num <= 1:
        return mask
    largest = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    return np.where(labels == largest, 255, 0).astype(np.uint8)


def extract_sprite(bgr, box, method="fill", pad=10):
    h, w = bgr.shape[:2]
    x0, y0, x1, y1 = box
    x0p, y0p = max(0, x0 - pad), max(0, y0 - pad)
    x1p, y1p = min(w, x1 + pad), min(h, y1 + pad)
    crop = bgr[y0p:y1p, x0p:x1p].copy()
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    ch, cw = gray.shape
    cx = min(max((x0 + x1) // 2 - x0p, 0), cw - 1)
    cy = min(max((y0 + y1) // 2 - y0p, 0), ch - 1)

    dark = (gray < 100).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    connected = cv2.dilate(dark, kernel, 1)
    num, labels, _, cents = cv2.connectedComponentsWithStats(connected, 8)
    chosen = int(labels[cy, cx])
    if chosen == 0:
        best, bestd = 0, 1e9
        for i in range(1, num):
            d = (cents[i][0] - cx) ** 2 + (cents[i][1] - cy) ** 2
            if d < bestd:
                bestd, best = d, i
        chosen = best
    sel = np.where(labels == chosen, 255, 0).astype(np.uint8)
    char_dark = cv2.bitwise_and(dark, sel)
    closed = cv2.morphologyEx(char_dark, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 2)
    closed = cv2.dilate(closed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), 1)

    flooded = closed.copy()
    ff_mask = np.zeros((ch + 2, cw + 2), np.uint8)
    for x in range(cw):
        if flooded[0, x] == 0:
            cv2.floodFill(flooded, ff_mask, (x, 0), 128)
        if flooded[ch - 1, x] == 0:
            cv2.floodFill(flooded, ff_mask, (x, ch - 1), 128)
    for y in range(ch):
        if flooded[y, 0] == 0:
            cv2.floodFill(flooded, ff_mask, (0, y), 128)
        if flooded[y, cw - 1] == 0:
            cv2.floodFill(flooded, ff_mask, (cw - 1, y), 128)
    filled = largest_component(np.where(flooded == 128, 0, 255).astype(np.uint8))

    ys, xs = np.where(char_dark > 0)
    hull = np.zeros_like(gray)
    if len(xs) >= 3:
        pts = cv2.convexHull(np.stack([xs, ys], 1).astype(np.int32))
        cv2.fillConvexPoly(hull, pts, 255)

    if method == "hull" and (hull > 0).any():
        filled = hull

    filled = cv2.dilate(filled, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), 1)
    filled = cv2.GaussianBlur(filled, (3, 3), 0)
    rgba = cv2.cvtColor(crop, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = filled
    return rgba, (x0p, y0p, x1p, y1p), filled


def trim_green_crate(rgba):
    bgr = rgba[:, :, :3]
    alpha = rgba[:, :, 3]
    b, g, r = cv2.split(bgr)
    body = ((alpha > 20) & (g > 100) & (g > r + 12) & (g + 8 > b)).astype(np.uint8) * 255
    crown = ((alpha > 20) & (r > 165) & (g > 125) & (b < 145)).astype(np.uint8) * 255
    keep = cv2.bitwise_or(body, crown)
    keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)), 2)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    dark = ((gray < 95) & (alpha > 20)).astype(np.uint8) * 255
    near = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)), 1)
    keep = np.where((keep > 0) | ((dark > 0) & (near > 0)), 255, 0).astype(np.uint8)
    crate = ((r > 90) & (b > 90) & (g < 120) & (r > g + 8)).astype(np.uint8) * 255
    keep[crate > 0] = 0
    ys, _ = np.where(body > 0)
    if len(ys):
        feet = int(np.percentile(ys, 98))
        keep[min(keep.shape[0], feet + 7) :, :] = 0
    keep = largest_component(keep)
    flood = keep.copy()
    ff_mask = np.zeros((keep.shape[0] + 2, keep.shape[1] + 2), np.uint8)
    cv2.floodFill(flood, ff_mask, (0, 0), 128)
    keep = np.where(flood == 128, keep, 255).astype(np.uint8)
    platform = ((g > 90) & (b > 70) & (r < 170) & (g + 10 > r) & (np.abs(g.astype(np.int16) - b.astype(np.int16)) < 40)).astype(np.uint8)
    keep[platform > 0] = 0
    keep = largest_component(keep)
    keep = cv2.GaussianBlur(keep, (3, 3), 0)
    out = rgba.copy()
    out[:, :, 3] = np.minimum(alpha, keep)
    return out


def solidify_mask(mask):
    mask = (mask > 20).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)), 2)
    flood = mask.copy()
    ff = np.zeros((mask.shape[0] + 2, mask.shape[1] + 2), np.uint8)
    cv2.floodFill(flood, ff, (0, 0), 128)
    return np.where(flood == 128, mask, 255).astype(np.uint8)


def trim_sprite_background(rgba, name):
    bgr = rgba[:, :, :3]
    alpha = solidify_mask(rgba[:, :, 3])
    b, g, r = cv2.split(bgr)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    keep = alpha.copy()

    if name == "yellow":
        keep = alpha.copy()
        notes = ((gray < 100) & (alpha > 20)).astype(np.uint8) * 255
        num, labels, stats, cents = cv2.connectedComponentsWithStats(notes, 8)
        for i in range(1, num):
            # Music notes sit above-left of the head; headphones wrap the head.
            if cents[i][1] < keep.shape[0] * 0.42 and cents[i][0] < keep.shape[1] * 0.48:
                keep[labels == i] = 0
        keep = largest_component(keep)
    elif name == "green":
        return trim_green_crate(rgba)
    elif name in {"black", "white", "pink_right", "gray", "blue", "purple", "pink_bow"}:
        platform = ((g > 95) & (b > 70) & (r < 180) & (g + 12 > r) & (np.abs(g.astype(np.int16) - b.astype(np.int16)) < 45)).astype(np.uint8)
        vine = ((r > 70) & (b > 70) & (g < 110) & (r > g + 8) & (b > g)).astype(np.uint8)
        if name in {"black", "white", "pink_right", "gray", "blue", "pink_bow"}:
            keep[platform > 0] = 0
        if name == "purple":
            keep[vine > 0] = 0
        keep = largest_component(keep)
        # Restore dark outline around the remaining body.
        dark = ((gray < 95) & (alpha > 20)).astype(np.uint8) * 255
        near = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)), 1)
        keep = np.where((keep > 0) | ((dark > 0) & (near > 0)), 255, 0).astype(np.uint8)
        keep = largest_component(keep)
        body_ys, _ = np.where((keep > 0) & (platform == 0) & (vine == 0))
        if len(body_ys):
            feet = int(np.percentile(body_ys, 99))
            keep[min(keep.shape[0], feet + 6) :, :] = 0
            keep = largest_component(keep)

    keep = solidify_mask(keep)
    keep = cv2.GaussianBlur(keep, (3, 3), 0)
    out = rgba.copy()
    out[:, :, 3] = np.minimum(rgba[:, :, 3], keep)
    return out


EYES = {
    "pink_bow": [((99.3, 122.0), (7, 12)), ((117.7, 122.7), (7, 12))],
    "blue": [((103.4, 99.2), (6, 9)), ((116.9, 99.8), (6, 9))],
    "purple": [((75.9, 108.4), (6, 9)), ((88.8, 113.5), (6, 9))],
    "yellow": [((100.7, 110.8), (7, 11)), ((115.3, 111.1), (6, 11))],
    "black": [((67.0, 74.2), (7, 11)), ((86.1, 74.4), (6, 10))],
    "pink_right": [((66.9, 110.6), (6, 10)), ((81.3, 112.6), (6, 11))],
    "green": [((27.2, 96.7), (8, 13)), ((47.0, 92.5), (9, 13))],
    "gray": [((46.8, 64.5), (8, 13)), ((65.3, 65.0), (7, 13))],
}


def make_blink(rgba, name):
    blink = rgba.copy()
    alpha = blink[:, :, 3]
    if name not in EYES:
        return blink
    for (cx, cy), (rx, ry) in EYES[name]:
        x0 = max(0, int(cx - rx - 4))
        y0 = max(0, int(cy - ry - 4))
        x1 = min(blink.shape[1], int(cx + rx + 5))
        y1 = min(blink.shape[0], int(cy + ry + 5))
        patch = blink[y0:y1, x0:x1, :3]
        patch_alpha = alpha[y0:y1, x0:x1]
        gray = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY)
        face = patch[(patch_alpha > 180) & (gray > 90)]
        if len(face) == 0:
            face = patch[patch_alpha > 180]
        if len(face) == 0:
            continue
        fill = np.median(face, axis=0).astype(np.uint8)
        cv2.ellipse(blink, (int(round(cx)), int(round(cy))), (rx + 1, ry + 1), 0, 0, 360, (*fill.tolist(), 255), -1)
        lid = (42, 36, 48, 255) if name != "black" else (28, 18, 24, 255)
        cv2.ellipse(blink, (int(round(cx)), int(round(cy))), (rx + 2, 1), 0, 0, 360, lid, -1)
    blink[:, :, 3] = alpha
    return blink


FILL_DIRS = {
    "pink_bow": [(1, 0), (-1, 0), (0, -1), (0, 1)],
    "blue": [(0, -1), (-1, 0), (1, 0), (0, 1)],
    "purple": [(0, -1), (-1, 0), (1, 0), (0, 1)],
    "yellow": [(1, 0), (-1, 0), (0, 1), (0, -1)],
    "black": [(1, 0), (-1, 0), (0, -1), (0, 1)],
    "white": [(-1, 0), (1, 0), (0, -1), (0, 1)],
    "pink_right": [(-1, 0), (1, 0), (0, -1), (0, 1)],
    "green": [(1, 0), (0, 1), (-1, 0), (0, -1)],
    "gray": [(1, 0), (-1, 0), (0, -1), (0, 1)],
}

EXTRA_COVER = {
    "pink_bow": [((108, 404), (42, 16))],
    "blue": [((292, 506), (28, 18))],
    "purple": [((478, 606), (32, 24))],
    "yellow": [((116, 792), (48, 18))],
    "black": [((530, 910), (46, 16))],
    "white": [((1788, 356), (52, 16))],
    "pink_right": [((1628, 676), (48, 16))],
    "green": [((1788, 900), (46, 18))],
    "gray": [((1572, 1056), (62, 20)), ((1508, 1048), (36, 18))],
}


def fill_mask_directional(bgr, mask, occupied, directions):
    result = bgr.copy()
    h, w = mask.shape
    ys, xs = np.where(mask > 0)
    for y, x in zip(ys, xs):
        copied = False
        for dx, dy in directions:
            sx, sy = int(x), int(y)
            for _ in range(240):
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


def restore_decorations(original, cleaned, character_mask):
    result = cleaned.copy()
    b, g, r = cv2.split(original)
    gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)
    blocked = cv2.dilate(character_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)

    # Music notes above the yellow character.
    notes = np.zeros(original.shape[:2], np.uint8)
    notes[640:735, 8:108] = ((gray[640:735, 8:108] < 95) & (r[640:735, 8:108] < 110)).astype(np.uint8) * 255
    notes = cv2.dilate(notes, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), 1)
    notes[blocked > 0] = 0
    result[notes > 0] = original[notes > 0]

    # Wooden crate beside the green character.
    crate = ((r > 90) & (b > 90) & (g < 130) & (r > g + 6)).astype(np.uint8) * 255
    crate_roi = np.zeros_like(crate)
    crate_roi[760:930, 1640:1760] = crate[760:930, 1640:1760]
    crate_roi = cv2.dilate(crate_roi, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), 1)
    crate_roi[blocked > 0] = 0
    result[crate_roi > 0] = original[crate_roi > 0]

    # Vine under the purple character, excluding the character body.
    vine = ((r > 70) & (b > 70) & (g < 115) & (r > g + 6) & (b + 4 > g)).astype(np.uint8) * 255
    vine_roi = np.zeros_like(vine)
    vine_roi[500:620, 360:560] = vine[500:620, 360:560]
    body = ((r > 90) & (b > 110) & (g < 120) & (b > r - 10)).astype(np.uint8) * 255
    vine_roi[body > 0] = 0
    vine_roi[blocked > 0] = 0
    vine_roi = cv2.dilate(vine_roi, np.ones((3, 3), np.uint8), 1)
    vine_roi[blocked > 0] = 0
    result[vine_roi > 0] = original[vine_roi > 0]
    return result


def clean_background(bgr, sprites):
    # sprites: (name, rgba, placed, original_mask)
    items = []
    full = np.zeros(bgr.shape[:2], np.uint8)
    for name, rgba, placed, original_mask in sprites:
        x0, y0, x1, y1 = placed
        local = solidify_mask(original_mask)
        mask = np.zeros(bgr.shape[:2], np.uint8)
        mask[y0:y1, x0:x1] = local
        for (cx, cy), (rx, ry) in EXTRA_COVER.get(name, []):
            cv2.ellipse(mask, (cx, cy), (rx, ry), 0, 0, 360, 255, -1)
        if name == "green":
            roi = bgr
            bb, gg, rr = cv2.split(roi)
            crate = ((rr > 90) & (bb > 90) & (gg < 130) & (rr > gg + 6)).astype(np.uint8) * 255
            crate = cv2.dilate(crate, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)
            mask[crate > 0] = 0
        mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)), 1)
        # Feet and contact shadows sit slightly below the extracted body.
        ys, xs = np.where(mask > 0)
        if len(ys):
            feet = int(np.percentile(ys, 96))
            x_left, x_right = int(xs.min()), int(xs.max())
            mask[feet : min(mask.shape[0], feet + 14), x_left:x_right] = 255
        items.append((name, mask))
        full = np.maximum(full, mask)

    result = bgr.copy()
    occupied = full.copy()
    for name, mask in items:
        result = fill_mask_directional(result, mask, occupied, FILL_DIRS[name])
        occupied[mask > 0] = 0

    # Second pass: remove leftover original character pixels the first mask missed.
    leftover = np.zeros(bgr.shape[:2], np.uint8)
    diff = np.abs(result.astype(np.int16) - bgr.astype(np.int16)).mean(axis=2)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    for name, mask in items:
        region = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)), 1)
        leftover[(region > 0) & (diff < 10) & (gray < 110)] = 255
    leftover = cv2.dilate(leftover, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)), 1)
    if leftover.any():
        occupied = leftover.copy()
        result = fill_mask_directional(result, leftover, occupied, [(1, 0), (-1, 0), (0, -1), (0, 1)])
        full = np.maximum(full, leftover)

    result = restore_decorations(bgr, result, full)

    seam = cv2.dilate(full, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)
    seam = cv2.bitwise_and(seam, cv2.bitwise_not(cv2.erode(full, np.ones((3, 3), np.uint8), 1)))
    blurred = cv2.GaussianBlur(result, (3, 3), 0)
    result[seam > 0] = blurred[seam > 0]
    return result


def save_rgba(path, rgba):
    Image.fromarray(cv2.cvtColor(rgba, cv2.COLOR_BGRA2RGBA)).save(path)


def magenta_preview(rgba):
    mag = np.zeros_like(rgba)
    mag[:, :, 0] = 255
    mag[:, :, 2] = 255
    mag[:, :, 3] = 255
    alpha = rgba[:, :, 3].astype(np.float32) / 255.0
    for c in range(3):
        mag[:, :, c] = (rgba[:, :, c] * alpha + mag[:, :, c] * (1.0 - alpha)).astype(np.uint8)
    return mag


def composite(background, sprites):
    canvas = background.copy()
    for rgba, (x0, y0, x1, y1) in sprites:
        roi = canvas[y0:y1, x0:x1]
        alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
        roi[:] = (rgba[:, :, :3].astype(np.float32) * alpha + roi.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)
    return canvas


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    menu = cv2.imread(str(SRC), cv2.IMREAD_COLOR)
    play = cv2.imread(str(PLAY), cv2.IMREAD_COLOR)
    masks = []
    sprites = []

    for char in CHARS:
        rgba, placed, mask = extract_sprite(menu, char["box"], char["method"])
        original_mask = mask.copy()
        rgba = trim_sprite_background(rgba, char["name"])
        blink = make_blink(rgba, char["name"])
        save_rgba(OUT / f"{char['name']}.png", rgba)
        save_rgba(OUT / f"{char['name']}_blink.png", blink)
        save_rgba(DATA / f"menu_char_{char['name']}.png", rgba)
        save_rgba(DATA / f"menu_char_{char['name']}_blink.png", blink)
        cv2.imwrite(str(OUT / f"{char['name']}_mag.png"), magenta_preview(rgba))
        cv2.imwrite(str(OUT / f"{char['name']}_blink_mag.png"), magenta_preview(blink))
        masks.append((placed, original_mask))
        sprites.append((char["name"], rgba, placed, original_mask))
        print(char["name"], "placed", placed, "opaque", int((rgba[:, :, 3] > 20).sum()))

    clean_menu = clean_background(menu, sprites)
    clean_play = clean_background(play, sprites)
    rest_sprites = [(rgba, placed) for _, rgba, placed, _ in sprites]
    cv2.imwrite(str(DATA / "menu_background_clean.png"), clean_menu)
    cv2.imwrite(str(DATA / "play_background_clean.png"), clean_play)
    cv2.imwrite(str(OUT / "menu_clean_preview.png"), clean_menu)
    cv2.imwrite(str(OUT / "play_clean_preview.png"), clean_play)
    cv2.imwrite(str(OUT / "menu_rest_preview.png"), composite(clean_menu, rest_sprites))
    cv2.imwrite(str(OUT / "play_rest_preview.png"), composite(clean_play, rest_sprites))
    print("wrote clean backgrounds")


if __name__ == "__main__":
    main()
