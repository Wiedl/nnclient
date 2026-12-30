from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"D:\NNclient")
DATA = ROOT / "data"
SRC = ROOT / "build" / "data"
OUT = ROOT / "tools" / "chars"
MENU = cv2.imread(str(DATA / "menu_background.png"), cv2.IMREAD_COLOR)
PLAY = cv2.imread(str(DATA / "play_background.png"), cv2.IMREAD_COLOR)

# Old placed rects of the extracted sprites.
OLD = {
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


def save_rgba(path, rgba):
    Image.fromarray(cv2.cvtColor(rgba, cv2.COLOR_BGRA2RGBA)).save(path)


def magenta_preview(rgba):
    mag = np.zeros((rgba.shape[0], rgba.shape[1], 3), np.uint8)
    mag[:] = (255, 0, 255)
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    return (rgba[:, :, :3].astype(np.float32) * alpha + mag.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)


def load_sprite(name):
    return cv2.imread(str(SRC / f"menu_char_{name}.png"), cv2.IMREAD_UNCHANGED)


def opaque_bbox(rgba, thr=20):
    ys, xs = np.where(rgba[:, :, 3] > thr)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def sample_body_color(rgba):
    alpha = rgba[:, :, 3]
    gray = cv2.cvtColor(rgba[:, :, :3], cv2.COLOR_BGR2GRAY)
    sel = (alpha > 180) & (gray > 80) & (gray < 210)
    pix = rgba[:, :, :3][sel]
    if len(pix) == 0:
        pix = rgba[:, :, :3][alpha > 180]
    return np.median(pix, axis=0).astype(np.uint8)


def sample_outline_color(rgba):
    alpha = rgba[:, :, 3]
    gray = cv2.cvtColor(rgba[:, :, :3], cv2.COLOR_BGR2GRAY)
    sel = (alpha > 180) & (gray < 70)
    pix = rgba[:, :, :3][sel]
    if len(pix) == 0:
        return np.array([48, 36, 62], np.uint8)
    return np.median(pix, axis=0).astype(np.uint8)


def remove_platform(rgba, name):
    out = rgba.copy()
    b, g, r = cv2.split(out[:, :, :3])
    alpha = out[:, :, 3]
    platform = (alpha > 20) & (g > 115) & (b > 85) & (r < 200) & (g.astype(np.int16) + 6 > r.astype(np.int16)) & (np.abs(g.astype(np.int16) - b.astype(np.int16)) < 55)
    if name == "green":
        # Green body is also green; only drop the lighter platform strip at the bottom.
        h = out.shape[0]
        platform[: int(h * 0.72), :] = False
        body = (g > 100) & (g > r + 12) & (g + 8 > b) & (r < 170)
        platform = platform & ~body
    if name == "purple":
        vine = (alpha > 20) & (r > 70) & (b > 70) & (g < 120) & (r > g + 8) & (b > g)
        # Keep the round body; drop vine pixels that sit outside the head/body core.
        core = np.zeros(alpha.shape, np.uint8)
        cv2.ellipse(core, (58, 78), (46, 50), 0, 0, 360, 255, -1)
        cv2.ellipse(core, (42, 128), (16, 22), 0, 0, 360, 255, -1)
        cv2.ellipse(core, (74, 130), (16, 22), 0, 0, 360, 255, -1)
        cv2.ellipse(core, (28, 100), (16, 14), 0, 0, 360, 255, -1)
        cv2.ellipse(core, (90, 102), (16, 14), 0, 0, 360, 255, -1)
        vine = vine & (core == 0)
        platform = vine
    out[:, :, 3][platform] = 0
    return out


def draw_lower_body(canvas, cx, top_y, body_w, body_h, body, shade, outline, feet=True):
    overlay = Image.new("RGBA", (canvas.shape[1], canvas.shape[0]), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    ow = 5
    body_box = (cx - body_w // 2, top_y, cx + body_w // 2, top_y + body_h)
    draw.ellipse((body_box[0] - ow, body_box[1] - ow, body_box[2] + ow, body_box[3] + ow), fill=(*outline.tolist(), 255))
    if feet:
        foot_w, foot_h = max(16, body_w // 5), max(12, body_h // 6)
        fy = top_y + body_h - foot_h // 2
        for fx in (cx - body_w // 4, cx + body_w // 4):
            draw.ellipse((fx - foot_w - ow, fy - foot_h - ow, fx + foot_w + ow, fy + foot_h + ow), fill=(*outline.tolist(), 255))
    draw.ellipse(body_box, fill=(*body.tolist(), 255))
    # soft shade on the lower half
    shade_box = (cx - body_w // 2 + 6, top_y + body_h // 3, cx + body_w // 2 - 4, top_y + body_h - 4)
    draw.ellipse(shade_box, fill=(*shade.tolist(), 255))
    if feet:
        foot_w, foot_h = max(16, body_w // 5), max(12, body_h // 6)
        fy = top_y + body_h - foot_h // 2
        for fx in (cx - body_w // 4, cx + body_w // 4):
            draw.ellipse((fx - foot_w, fy - foot_h, fx + foot_w, fy + foot_h), fill=(*shade.tolist(), 255))
    drawn = cv2.cvtColor(np.array(overlay), cv2.COLOR_RGBA2BGRA)
    alpha = drawn[:, :, 3:4].astype(np.float32) / 255.0
    canvas[:] = (drawn.astype(np.float32) * alpha + canvas.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)


def paste(dst, src, x, y):
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x0 >= x1 or y0 >= y1:
        return
    sx0, sy0 = x0 - x, y0 - y
    roi = dst[y0:y1, x0:x1]
    piece = src[sy0 : sy0 + (y1 - y0), sx0 : sx0 + (x1 - x0)]
    alpha = piece[:, :, 3:4].astype(np.float32) / 255.0
    roi[:] = (piece.astype(np.float32) * alpha + roi.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)


def complete_sprite(name, extra_h, body_scale=0.78, cut_ratio=0.78):
    src = remove_platform(load_sprite(name), name)
    x0, y0, x1, y1 = opaque_bbox(src)
    body = sample_body_color(src)
    outline = sample_outline_color(src)
    shade = np.clip(body.astype(np.int16) - 28, 0, 255).astype(np.uint8)
    h, w = src.shape[:2]
    canvas = np.zeros((h + extra_h, w, 4), np.uint8)
    cx = (x0 + x1) // 2
    body_w = int((x1 - x0) * body_scale)
    body_h = int(extra_h + (y1 - y0) * 0.28)
    top_y = int(y0 + (y1 - y0) * cut_ratio)
    draw_lower_body(canvas, cx, top_y, body_w, body_h, body, shade, outline, feet=True)
    # Keep original art above the crop line, including outline.
    keep = src.copy()
    cut = int(y0 + (y1 - y0) * min(0.92, cut_ratio + 0.12))
    keep[cut:, :, 3] = 0
    paste(canvas, keep, 0, 0)
    # Restore original side outlines and any original pixels that belong to the head.
    paste(canvas, src, 0, 0)
    # After pasting the full original, the flat crop remains. Cover the flat bottom
    # with the rounded body while keeping the original upper art.
    cover = src.copy()
    cover[:cut, :, 3] = 0
    # Do not restore leftover platform pixels.
    canvas_cover_mask = cover[:, :, 3] > 20
    # redraw body over the cropped bottom, then restore original upper pixels
    draw_lower_body(canvas, cx, top_y, body_w, body_h, body, shade, outline, feet=True)
    paste(canvas, keep, 0, 0)
    return canvas, body, outline


def make_blink(rgba, name, dy=0):
    blink = rgba.copy()
    if name not in EYES:
        return blink
    alpha = blink[:, :, 3]
    for (cx, cy), (rx, ry) in EYES[name]:
        cx, cy = int(round(cx)), int(round(cy + dy))
        x0 = max(0, cx - rx - 4)
        y0 = max(0, cy - ry - 4)
        x1 = min(blink.shape[1], cx + rx + 5)
        y1 = min(blink.shape[0], cy + ry + 5)
        patch = blink[y0:y1, x0:x1, :3]
        patch_alpha = alpha[y0:y1, x0:x1]
        gray = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY)
        face = patch[(patch_alpha > 180) & (gray > 90)]
        if len(face) == 0:
            face = patch[patch_alpha > 180]
        if len(face) == 0:
            continue
        fill = np.median(face, axis=0).astype(np.uint8)
        cv2.ellipse(blink, (cx, cy), (rx + 1, ry + 1), 0, 0, 360, (*fill.tolist(), 255), -1)
        lid = (42, 36, 48, 255) if name != "black" else (28, 18, 24, 255)
        cv2.ellipse(blink, (cx, cy), (rx + 2, 1), 0, 0, 360, lid, -1)
    blink[:, :, 3] = alpha
    return blink


def restore_vine(clean, original):
    result = clean.copy()
    # Copy the visible original vine back, then fill the hidden middle with a cloned segment.
    result[528:642, 358:428] = original[528:642, 358:428]
    donor = original[548:590, 392:424].copy()
    # stamp donor along the gap
    x = 424
    y = 556
    while x < 500:
        h, w = donor.shape[:2]
        y1 = min(result.shape[0], y + h)
        x1 = min(result.shape[1], x + w)
        result[y:y1, x:x1] = donor[: y1 - y, : x1 - x]
        x += 18
        y += 4
    return result


def paste_bgr(dst, src_rgba, x, y):
    h, w = src_rgba.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x0 >= x1 or y0 >= y1:
        return
    sx0, sy0 = x0 - x, y0 - y
    roi = dst[y0:y1, x0:x1]
    piece = src_rgba[sy0 : sy0 + (y1 - y0), sx0 : sx0 + (x1 - x0)]
    alpha = piece[:, :, 3:4].astype(np.float32) / 255.0
    roi[:] = (piece[:, :, :3].astype(np.float32) * alpha + roi.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clean_menu = cv2.imread(str(SRC / "menu_background_clean.png"), cv2.IMREAD_COLOR)
    clean_play = cv2.imread(str(SRC / "play_background_clean.png"), cv2.IMREAD_COLOR)
    clean_menu = restore_vine(clean_menu, MENU)
    clean_play = restore_vine(clean_play, PLAY)

    completed = {}
    places = {}
    specs = {
        "pink_bow": dict(extra_h=78, body_scale=0.72, cut_ratio=0.70),
        "gray": dict(extra_h=86, body_scale=0.62, cut_ratio=0.62),
        "green": dict(extra_h=46, body_scale=0.70, cut_ratio=0.74),
        "pink_right": dict(extra_h=42, body_scale=0.70, cut_ratio=0.76),
        "white": dict(extra_h=28, body_scale=0.68, cut_ratio=0.80),
        "blue": dict(extra_h=18, body_scale=0.70, cut_ratio=0.82),
        "black": dict(extra_h=16, body_scale=0.72, cut_ratio=0.84),
    }

    for name in OLD:
        if name in specs:
            rgba, _, _ = complete_sprite(name, **specs[name])
        else:
            rgba = remove_platform(load_sprite(name), name)
        blink = make_blink(rgba, name)
        completed[name] = rgba
        x, y, w, h = OLD[name]
        # Keep the original top-left; taller sprites grow downward.
        places[name] = (x, y, rgba.shape[1], rgba.shape[0])
        save_rgba(DATA / f"menu_char_{name}.png", rgba)
        save_rgba(DATA / f"menu_char_{name}_blink.png", blink)
        cv2.imwrite(str(OUT / f"{name}_mag.png"), magenta_preview(rgba))
        cv2.imwrite(str(OUT / f"{name}_blink_mag.png"), magenta_preview(blink))
        print(name, "size", rgba.shape[1], rgba.shape[0], "place", places[name], "opaque", int((rgba[:, :, 3] > 20).sum()))

    cv2.imwrite(str(DATA / "menu_background_clean.png"), clean_menu)
    cv2.imwrite(str(DATA / "play_background_clean.png"), clean_play)

    menu_prev = clean_menu.copy()
    play_prev = clean_play.copy()
    for name, rgba in completed.items():
        x, y, _, _ = places[name]
        paste_bgr(menu_prev, rgba, x, y)
        paste_bgr(play_prev, rgba, x, y)
    cv2.imwrite(str(OUT / "menu_rest_preview.png"), menu_prev)
    cv2.imwrite(str(OUT / "play_rest_preview.png"), play_prev)
    cv2.imwrite(str(OUT / "menu_clean_preview.png"), clean_menu)
    print("done")
    for name, rect in places.items():
        print("RECT", name, rect)


if __name__ == "__main__":
    main()
