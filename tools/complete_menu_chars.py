from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(r"D:\NNclient")
DATA = ROOT / "data"
OUT = ROOT / "tools" / "chars"
MENU = cv2.imread(str(DATA / "menu_background.png"), cv2.IMREAD_COLOR)
PLAY = cv2.imread(str(DATA / "play_background.png"), cv2.IMREAD_COLOR)

OUTLINE = (42, 32, 62, 255)
SCALE = 4


def rgba_from_bgr(bgr, alpha):
    rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = alpha
    return rgba


def save_rgba(path, rgba):
    Image.fromarray(cv2.cvtColor(rgba, cv2.COLOR_BGRA2RGBA)).save(path)


def magenta_preview(rgba):
    mag = np.zeros((rgba.shape[0], rgba.shape[1], 3), np.uint8)
    mag[:] = (255, 0, 255)
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    return (rgba[:, :, :3].astype(np.float32) * alpha + mag.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)


def largest_component(mask):
    num, labels, stats, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), 8)
    if num <= 1:
        return mask
    largest = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    return np.where(labels == largest, 255, 0).astype(np.uint8)


def extract_visible(box, keep_fn, pad=8):
    x0, y0, x1, y1 = box
    h, w = MENU.shape[:2]
    x0p, y0p = max(0, x0 - pad), max(0, y0 - pad)
    x1p, y1p = min(w, x1 + pad), min(h, y1 + pad)
    crop = MENU[y0p:y1p, x0p:x1p].copy()
    mask = keep_fn(crop).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 2)
    mask = largest_component(mask)
    flood = mask.copy()
    ff = np.zeros((mask.shape[0] + 2, mask.shape[1] + 2), np.uint8)
    cv2.floodFill(flood, ff, (0, 0), 128)
    mask = np.where(flood == 128, mask, 255).astype(np.uint8)
    mask = cv2.GaussianBlur(mask, (3, 3), 0)
    return rgba_from_bgr(crop, mask), (x0p, y0p, x1p, y1p)


def sky_or_platform(bgr):
    b, g, r = cv2.split(bgr)
    sky = (b > 180) & (r > 160) & (g > 140) & (np.abs(r.astype(np.int16) - b.astype(np.int16)) < 50)
    platform = (g > 120) & (b > 90) & (r < 190) & (g + 8 > r) & (np.abs(g.astype(np.int16) - b.astype(np.int16)) < 50)
    return sky | platform


def draw_tee(width, height, body, shade, highlight, extras=None, pose="stand"):
    img = Image.new("RGBA", (width * SCALE, height * SCALE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    w, h = width * SCALE, height * SCALE
    cx = w // 2
    body_r = int(min(w, h) * 0.34)
    body_cy = int(h * 0.42) if pose != "hang" else int(h * 0.38)
    outline_w = max(10, int(body_r * 0.16))

    def ellipse(xy, fill, outline=None, width=1):
        draw.ellipse(xy, fill=fill, outline=outline, width=width)

    # feet
    foot_w, foot_h = int(body_r * 0.42), int(body_r * 0.34)
    foot_y = body_cy + int(body_r * 0.78)
    feet = [
        (cx - int(body_r * 0.42), foot_y),
        (cx + int(body_r * 0.42), foot_y),
    ]
    if pose == "sit":
        foot_y = body_cy + int(body_r * 0.70)
        feet = [
            (cx - int(body_r * 0.55), foot_y),
            (cx + int(body_r * 0.55), foot_y),
        ]
    if pose == "hang":
        foot_y = body_cy + int(body_r * 0.92)
        feet = [
            (cx - int(body_r * 0.28), foot_y),
            (cx + int(body_r * 0.28), foot_y),
        ]

    # outline pass
    for fx, fy in feet:
        ellipse((fx - foot_w - outline_w, fy - foot_h - outline_w, fx + foot_w + outline_w, fy + foot_h + outline_w), OUTLINE)
    ellipse((cx - body_r - outline_w, body_cy - body_r - outline_w, cx + body_r + outline_w, body_cy + body_r + outline_w), OUTLINE)

    # arms
    arm_w, arm_h = int(body_r * 0.34), int(body_r * 0.28)
    if pose == "hang":
        arms = [
            (cx - int(body_r * 0.95), body_cy + int(body_r * 0.05)),
            (cx + int(body_r * 0.95), body_cy + int(body_r * 0.05)),
        ]
    elif pose == "sit":
        arms = [
            (cx - int(body_r * 0.92), body_cy + int(body_r * 0.28)),
            (cx + int(body_r * 0.92), body_cy + int(body_r * 0.22)),
        ]
    else:
        arms = [
            (cx - int(body_r * 0.95), body_cy + int(body_r * 0.18)),
            (cx + int(body_r * 0.95), body_cy + int(body_r * 0.18)),
        ]
    for ax, ay in arms:
        ellipse((ax - arm_w - outline_w, ay - arm_h - outline_w, ax + arm_w + outline_w, ay + arm_h + outline_w), OUTLINE)

    # fill
    for fx, fy in feet:
        ellipse((fx - foot_w, fy - foot_h, fx + foot_w, fy + foot_h), shade)
    for ax, ay in arms:
        ellipse((ax - arm_w, ay - arm_h, ax + arm_w, ay + arm_h), shade)
    ellipse((cx - body_r, body_cy - body_r, cx + body_r, body_cy + body_r), body)
    # shade and highlight
    ellipse((cx - int(body_r * 0.72), body_cy + int(body_r * 0.05), cx + int(body_r * 0.78), body_cy + int(body_r * 0.86)), shade)
    ellipse((cx - int(body_r * 0.55), body_cy - int(body_r * 0.62), cx + int(body_r * 0.10), body_cy - int(body_r * 0.05)), highlight)

    if extras:
        extras(draw, cx, body_cy, body_r, outline_w, SCALE)

    img = img.resize((width, height), Image.Resampling.LANCZOS)
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA)


def paste_rgba(dst, src, x, y):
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


def add_outline(rgba, radius=3):
    alpha = rgba[:, :, 3]
    mask = (alpha > 40).astype(np.uint8) * 255
    dil = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (radius * 2 + 1, radius * 2 + 1)), 1)
    edge = cv2.subtract(dil, mask)
    out = rgba.copy()
    out[edge > 0] = (62, 32, 42, 255)
    # restore interior
    interior = mask > 0
    out[interior] = rgba[interior]
    out[:, :, 3] = np.maximum(out[:, :, 3], dil)
    return out


def eyes(draw, cx, cy, body_r, color, scale, dx=0.28, dy=-0.02, ew=0.13, eh=0.22):
    for side in (-1, 1):
        ex = cx + int(side * body_r * dx)
        ey = cy + int(body_r * dy)
        rx, ry = int(body_r * ew), int(body_r * eh)
        draw.ellipse((ex - rx, ey - ry, ex + rx, ey + ry), fill=color)


def blink_from_eyes(rgba, eye_boxes, lid_color):
    blink = rgba.copy()
    for (cx, cy, rx, ry) in eye_boxes:
        x0, y0 = max(0, cx - rx - 3), max(0, cy - ry - 3)
        x1, y1 = min(blink.shape[1], cx + rx + 4), min(blink.shape[0], cy + ry + 4)
        patch = blink[y0:y1, x0:x1]
        face = patch[patch[:, :, 3] > 180][:, :3]
        if len(face) == 0:
            continue
        fill = np.median(face, axis=0).astype(np.uint8)
        cv2.ellipse(blink, (cx, cy), (rx + 1, ry + 1), 0, 0, 360, (*fill.tolist(), 255), -1)
        cv2.ellipse(blink, (cx, cy), (rx + 2, 1), 0, 0, 360, (*lid_color, 255), -1)
    blink[:, :, 3] = rgba[:, :, 3]
    return blink


def find_eyes(rgba):
    gray = cv2.cvtColor(rgba[:, :, :3], cv2.COLOR_BGR2GRAY)
    dark = ((gray < 70) & (rgba[:, :, 3] > 180)).astype(np.uint8) * 255
    num, labels, stats, cents = cv2.connectedComponentsWithStats(dark, 8)
    eyes_found = []
    for i in range(1, num):
        area = stats[i, cv2.CC_STAT_AREA]
        if 20 <= area <= 400:
            eyes_found.append((int(cents[i][0]), int(cents[i][1]), max(4, stats[i, cv2.CC_STAT_WIDTH] // 2), max(6, stats[i, cv2.CC_STAT_HEIGHT] // 2)))
    eyes_found.sort(key=lambda e: e[0])
    return eyes_found[:2]


def complete_from_visible(visible, body, shade, highlight, pose, extras, canvas_w, canvas_h, paste_xy):
    drawn = draw_tee(canvas_w, canvas_h, body, shade, highlight, extras=extras, pose=pose)
    paste_rgba(drawn, visible, paste_xy[0], paste_xy[1])
    return add_outline(drawn, 2)


def pink_bow_extras(draw, cx, cy, body_r, outline_w, scale):
    # hair bun
    bun = (92, 70, 128, 255)
    draw.ellipse((cx - int(body_r * 1.15) - outline_w, cy - int(body_r * 0.15) - outline_w, cx - int(body_r * 0.35) + outline_w, cy + int(body_r * 0.55) + outline_w), fill=OUTLINE)
    draw.ellipse((cx - int(body_r * 1.15), cy - int(body_r * 0.15), cx - int(body_r * 0.35), cy + int(body_r * 0.55)), fill=bun)
    # bow
    bow = (255, 140, 210, 255)
    bow_d = (210, 90, 170, 255)
    by = cy - int(body_r * 0.95)
    draw.polygon([(cx, by + 8), (cx - int(body_r * 0.85), by - int(body_r * 0.35)), (cx - int(body_r * 0.15), by + int(body_r * 0.15))], fill=OUTLINE)
    draw.polygon([(cx, by + 8), (cx + int(body_r * 0.85), by - int(body_r * 0.35)), (cx + int(body_r * 0.15), by + int(body_r * 0.15))], fill=OUTLINE)
    draw.polygon([(cx, by + 6), (cx - int(body_r * 0.72), by - int(body_r * 0.28)), (cx - int(body_r * 0.12), by + int(body_r * 0.10))], fill=bow)
    draw.polygon([(cx, by + 6), (cx + int(body_r * 0.72), by - int(body_r * 0.28)), (cx + int(body_r * 0.12), by + int(body_r * 0.10))], fill=bow)
    draw.ellipse((cx - 10, by - 4, cx + 10, by + 16), fill=bow_d)
    eyes(draw, cx, cy, body_r, (55, 40, 80, 255), scale)


def gray_extras(draw, cx, cy, body_r, outline_w, scale):
    pack = (196, 174, 220, 255)
    draw.ellipse((cx - int(body_r * 1.25) - outline_w, cy - int(body_r * 0.55) - outline_w, cx - int(body_r * 0.35) + outline_w, cy + int(body_r * 0.35) + outline_w), fill=OUTLINE)
    draw.ellipse((cx - int(body_r * 1.25), cy - int(body_r * 0.55), cx - int(body_r * 0.35), cy + int(body_r * 0.35)), fill=pack)
    eyes(draw, cx, cy, body_r, (40, 34, 58, 255), scale, dy=0.08)


def green_extras(draw, cx, cy, body_r, outline_w, scale):
    crown = (232, 186, 92, 255)
    gem = (186, 120, 210, 255)
    top = cy - body_r - int(body_r * 0.55)
    pts = [
        (cx - int(body_r * 0.55), cy - int(body_r * 0.72)),
        (cx - int(body_r * 0.38), top),
        (cx - int(body_r * 0.12), cy - int(body_r * 0.78)),
        (cx, top - 8),
        (cx + int(body_r * 0.12), cy - int(body_r * 0.78)),
        (cx + int(body_r * 0.38), top),
        (cx + int(body_r * 0.55), cy - int(body_r * 0.72)),
    ]
    outline_pts = [(x, y - 4) for x, y in pts]
    draw.polygon(outline_pts, fill=OUTLINE)
    draw.polygon(pts, fill=crown)
    draw.ellipse((cx - 8, cy - int(body_r * 0.95), cx + 8, cy - int(body_r * 0.72)), fill=gem)
    eyes(draw, cx, cy, body_r, (40, 36, 58, 255), scale, dx=0.26, dy=0.02)


def yellow_extras(draw, cx, cy, body_r, outline_w, scale):
    band = (70, 58, 96, 255)
    cup = (214, 168, 96, 255)
    draw.arc((cx - body_r - 6, cy - body_r - 10, cx + body_r + 6, cy + int(body_r * 0.2)), 200, 340, fill=OUTLINE, width=outline_w + 8)
    draw.arc((cx - body_r, cy - body_r - 4, cx + body_r, cy + int(body_r * 0.15)), 200, 340, fill=band, width=outline_w + 2)
    for side in (-1, 1):
        ex = cx + side * int(body_r * 0.92)
        ey = cy + int(body_r * 0.05)
        draw.ellipse((ex - 16 - outline_w, ey - 20 - outline_w, ex + 16 + outline_w, ey + 20 + outline_w), fill=OUTLINE)
        draw.ellipse((ex - 16, ey - 20, ex + 16, ey + 20), fill=cup)
    eyes(draw, cx, cy, body_r, (48, 38, 70, 255), scale)


def white_extras(draw, cx, cy, body_r, outline_w, scale):
    visor = (176, 92, 196, 255)
    y0 = cy - int(body_r * 0.18)
    draw.rectangle((cx - body_r - 2, y0 - 8, cx + body_r + 2, y0 + 10), fill=OUTLINE)
    draw.rectangle((cx - body_r + 4, y0 - 4, cx + body_r - 4, y0 + 6), fill=visor)
    draw.ellipse((cx + int(body_r * 0.78), cy - int(body_r * 0.22), cx + int(body_r * 1.12), cy + int(body_r * 0.18)), fill=OUTLINE)
    draw.ellipse((cx + int(body_r * 0.82), cy - int(body_r * 0.16), cx + int(body_r * 1.06), cy + int(body_r * 0.12)), fill=(210, 196, 230, 255))


def simple_eyes(color):
    def _extras(draw, cx, cy, body_r, outline_w, scale):
        eyes(draw, cx, cy, body_r, color, scale)

    return _extras


def black_extras(draw, cx, cy, body_r, outline_w, scale):
    eyes(draw, cx, cy, body_r, (232, 78, 150, 255), scale)


CHARS = {
    "pink_bow": {
        "size": (150, 190),
        "body": (214, 176, 196, 255),
        "shade": (186, 146, 172, 255),
        "highlight": (236, 206, 220, 255),
        "pose": "stand",
        "extras": pink_bow_extras,
        "place": (34, 250),
        "blink": True,
        "lid": (70, 52, 88),
    },
    "blue": {
        "size": (140, 150),
        "body": (168, 176, 246, 255),
        "shade": (132, 142, 220, 255),
        "highlight": (214, 220, 255, 255),
        "pose": "sit",
        "extras": simple_eyes((48, 42, 78, 255)),
        "place": (222, 378),
        "blink": True,
        "lid": (70, 62, 110),
    },
    "purple": {
        "size": (130, 170),
        "body": (156, 126, 206, 255),
        "shade": (124, 96, 176, 255),
        "highlight": (196, 170, 230, 255),
        "pose": "hang",
        "extras": simple_eyes((52, 40, 82, 255)),
        "place": (418, 468),
        "blink": True,
        "lid": (78, 58, 112),
    },
    "yellow": {
        "size": (160, 160),
        "body": (232, 188, 140, 255),
        "shade": (204, 156, 112, 255),
        "highlight": (246, 214, 176, 255),
        "pose": "sit",
        "extras": yellow_extras,
        "place": (38, 662),
        "blink": True,
        "lid": (92, 68, 58),
    },
    "black": {
        "size": (140, 150),
        "body": (86, 76, 118, 255),
        "shade": (64, 56, 92, 255),
        "highlight": (120, 108, 150, 255),
        "pose": "sit",
        "extras": black_extras,
        "place": (466, 786),
        "blink": True,
        "lid": (40, 32, 52),
    },
    "white": {
        "size": (160, 170),
        "body": (214, 200, 232, 255),
        "shade": (180, 166, 206, 255),
        "highlight": (236, 228, 246, 255),
        "pose": "stand",
        "extras": white_extras,
        "place": (1710, 214),
        "blink": False,
        "lid": (90, 80, 110),
    },
    "pink_right": {
        "size": (150, 160),
        "body": (214, 132, 206, 255),
        "shade": (184, 104, 180, 255),
        "highlight": (236, 176, 226, 255),
        "pose": "stand",
        "extras": simple_eyes((52, 40, 78, 255)),
        "place": (1554, 536),
        "blink": True,
        "lid": (96, 58, 96),
    },
    "green": {
        "size": (150, 190),
        "body": (128, 168, 124, 255),
        "shade": (98, 138, 100, 255),
        "highlight": (168, 200, 156, 255),
        "pose": "stand",
        "extras": green_extras,
        "place": (1708, 742),
        "blink": True,
        "lid": (56, 78, 58),
    },
    "gray": {
        "size": (170, 180),
        "body": (198, 180, 224, 255),
        "shade": (164, 146, 196, 255),
        "highlight": (226, 214, 240, 255),
        "pose": "stand",
        "extras": gray_extras,
        "place": (1478, 930),
        "blink": True,
        "lid": (86, 76, 112),
    },
}


def restore_vine(clean, original):
    result = clean.copy()
    # Keep the original vine wherever it is visible, then rebuild the hidden middle.
    vine_left = original[530:640, 360:430]
    result[530:640, 360:430] = vine_left
    # Draw a matching vine tube through the character gap.
    overlay = result.copy()
    pts = np.array([[400, 548], [430, 562], [460, 578], [490, 590], [520, 586]], np.int32)
    cv2.polylines(overlay, [pts], False, (92, 70, 118), 22, cv2.LINE_AA)
    cv2.polylines(overlay, [pts], False, (148, 112, 176), 14, cv2.LINE_AA)
    cv2.polylines(overlay, [pts], False, (176, 138, 198), 6, cv2.LINE_AA)
    mask = np.zeros(clean.shape[:2], np.uint8)
    cv2.polylines(mask, [pts], False, 255, 24, cv2.LINE_AA)
    # Do not cover the left original vine or the right platform edge.
    mask[:, :428] = 0
    result[mask > 0] = overlay[mask > 0]
    return result


def platform_mask(bgr):
    b, g, r = cv2.split(bgr)
    platform = (g > 115) & (b > 85) & (r < 200) & (g + 6 > r) & (np.abs(g.astype(np.int16) - b.astype(np.int16)) < 55)
    crate = (r > 90) & (b > 90) & (g < 140) & (r > g + 6)
    mask = (platform | crate).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)), 1)
    return mask


def make_front(original, char_boxes):
    front = np.zeros((original.shape[0], original.shape[1], 4), np.uint8)
    plat = platform_mask(original)
    keep = np.zeros(original.shape[:2], np.uint8)
    for x, y, w, h in char_boxes:
        x0, y0 = max(0, x - 8), max(0, y + int(h * 0.45))
        x1, y1 = min(original.shape[1], x + w + 8), min(original.shape[0], y + h + 18)
        keep[y0:y1, x0:x1] = 255
    mask = cv2.bitwise_and(plat, keep)
    mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)
    front[:, :, :3] = original
    front[:, :, 3] = mask
    return front


def composite(background, sprites, front=None):
    canvas = background.copy()
    for rgba, (x, y) in sprites:
        paste_rgba_bgr(canvas, rgba, x, y)
    if front is not None:
        paste_rgba_bgr(canvas, front, 0, 0)
    return canvas


def paste_rgba_bgr(dst_bgr, src_rgba, x, y):
    h, w = src_rgba.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst_bgr.shape[1], x + w), min(dst_bgr.shape[0], y + h)
    if x0 >= x1 or y0 >= y1:
        return
    sx0, sy0 = x0 - x, y0 - y
    roi = dst_bgr[y0:y1, x0:x1]
    piece = src_rgba[sy0 : sy0 + (y1 - y0), sx0 : sx0 + (x1 - x0)]
    alpha = piece[:, :, 3:4].astype(np.float32) / 255.0
    roi[:] = (piece[:, :, :3].astype(np.float32) * alpha + roi.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clean_menu = cv2.imread(str(DATA / "menu_background_clean.png"), cv2.IMREAD_COLOR)
    clean_play = cv2.imread(str(DATA / "play_background_clean.png"), cv2.IMREAD_COLOR)
    clean_menu = restore_vine(clean_menu, MENU)
    clean_play = restore_vine(clean_play, PLAY)

    placed = []
    sprites = []
    boxes = []
    for name, spec in CHARS.items():
        w, h = spec["size"]
        rgba = draw_tee(w, h, spec["body"], spec["shade"], spec["highlight"], extras=spec["extras"], pose=spec["pose"])
        rgba = add_outline(rgba, 2)
        blink = blink_from_eyes(rgba, find_eyes(rgba), spec["lid"]) if spec["blink"] else rgba.copy()
        save_rgba(DATA / f"menu_char_{name}.png", rgba)
        save_rgba(DATA / f"menu_char_{name}_blink.png", blink)
        save_rgba(OUT / f"{name}.png", rgba)
        cv2.imwrite(str(OUT / f"{name}_mag.png"), magenta_preview(rgba))
        cv2.imwrite(str(OUT / f"{name}_blink_mag.png"), magenta_preview(blink))
        x, y = spec["place"]
        sprites.append((rgba, (x, y)))
        boxes.append((x, y, w, h))
        placed.append((name, x, y, w, h))
        print(name, "place", x, y, w, h, "eyes", find_eyes(rgba), "opaque", int((rgba[:, :, 3] > 20).sum()))

    front_menu = make_front(MENU, boxes)
    front_play = make_front(PLAY, boxes)
    save_rgba(DATA / "menu_background_front.png", front_menu)
    save_rgba(DATA / "play_background_front.png", front_play)
    cv2.imwrite(str(DATA / "menu_background_clean.png"), clean_menu)
    cv2.imwrite(str(DATA / "play_background_clean.png"), clean_play)
    cv2.imwrite(str(OUT / "menu_clean_preview.png"), clean_menu)
    cv2.imwrite(str(OUT / "play_clean_preview.png"), clean_play)
    cv2.imwrite(str(OUT / "menu_rest_preview.png"), composite(clean_menu, sprites, front_menu))
    cv2.imwrite(str(OUT / "play_rest_preview.png"), composite(clean_play, sprites, front_play))
    cv2.imwrite(str(OUT / "menu_full_preview.png"), composite(clean_menu, sprites, None))
    print("wrote completed characters")
    for item in placed:
        print("RECT", item)


if __name__ == "__main__":
    main()
