from pathlib import Path

import cv2
import numpy as np

ROOT = Path(r"D:\NNclient")
DATA = ROOT / "data"
OUT = ROOT / "tools" / "chars"

# Character contact regions that must stay attached to platforms / vine.
CONTACTS = {
    "pink_bow": (38, 276, 178, 422),
    "blue": (226, 382, 358, 518),
    "purple": (420, 468, 538, 622),
    "yellow": (36, 668, 198, 822),
    "black": (468, 788, 596, 932),
    "white": (1708, 218, 1872, 378),
    "pink_right": (1552, 542, 1708, 698),
    "green": (1708, 748, 1858, 928),
    "gray": (1458, 970, 1660, 1080),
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
    r16 = r.astype(np.int16)
    g16 = g.astype(np.int16)
    return (r > 88) & (b > 88) & (g < 135) & (r16 > g16 + 6)


def character_body_mask(bgr, name, box):
    x0, y0, x1, y1 = box
    roi = bgr[y0:y1, x0:x1]
    b, g, r = cv2.split(roi)
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    body = np.zeros(gray.shape, np.uint8)
    if name == "pink_bow":
        body[(r > 140) & (b > 120) & (g < 170)] = 255
        body[(r > 90) & (b > 90) & (g < 120) & (gray < 160)] = 255
    elif name == "blue":
        body[(b > 140) & (b > r + 10) & (g > 110)] = 255
    elif name == "purple":
        body[(b > 110) & (r > 90) & (g < 140) & (b > g + 8)] = 255
    elif name == "yellow":
        body[(r > 150) & (g > 120) & (b < 150)] = 255
        body[(gray < 90) & (r < 120)] = 255
    elif name == "black":
        body[(gray < 80) & (r < 90) & (b < 90)] = 255
        body[(r > 140) & (b > 80) & (g < 90)] = 255
    elif name == "white":
        body[(gray > 150) & (r > 150) & (b > 150)] = 255
        body[(r > 140) & (b > 140) & (g > 110) & (g < 180)] = 255
    elif name == "pink_right":
        body[(r > 150) & (b > 140) & (g > 110) & (g < 190)] = 255
    elif name == "green":
        body[(g > 110) & (g > r + 8) & (g + 10 > b) & (r < 175)] = 255
        body[(r > 165) & (g > 125) & (b < 145)] = 255
    elif name == "gray":
        body[(gray > 140) & (r > 140) & (b > 150)] = 255
        body[(b > 140) & (r > 90) & (g > 90) & (b > r)] = 255
    dark = (gray < 78).astype(np.uint8) * 255
    near = cv2.dilate(body, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)), 1)
    body = np.where((body > 0) | ((dark > 0) & (near > 0)), 255, 0).astype(np.uint8)
    body = cv2.dilate(body, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)
    full = np.zeros(bgr.shape[:2], np.uint8)
    full[y0:y1, x0:x1] = body
    return full


def make_front(bgr):
    h, w = bgr.shape[:2]
    keep = np.zeros((h, w), np.uint8)
    plat = platform_mask(bgr)
    vine = vine_mask(bgr)
    crate = crate_mask(bgr)

    # Platform tops and hanging vines stay in front of the characters.
    keep[plat] = 255
    keep[430:640, 350:560][vine[430:640, 350:560]] = 255
    keep[750:940, 1630:1770][crate[750:940, 1630:1770]] = 255

    bodies = np.zeros((h, w), np.uint8)
    for name, box in CONTACTS.items():
        bodies = np.maximum(bodies, character_body_mask(bgr, name, box))
    keep[bodies > 0] = 0
    keep[430:640, 350:560][vine[430:640, 350:560]] = 255
    keep[750:940, 1630:1770][crate[750:940, 1630:1770]] = 255

    # Keep a solid ledge in front of peeking / sitting feet.
    ledges = [
        (20, 390, 190, 430),
        (210, 490, 370, 530),
        (20, 790, 210, 840),
        (450, 890, 610, 940),
        (1680, 340, 1900, 390),
        (1530, 660, 1720, 710),
        (1680, 860, 1920, 940),
        (1440, 1035, 1680, 1080),
        (350, 520, 560, 640),
    ]
    ledge_mask = np.zeros((h, w), np.uint8)
    for x0, y0, x1, y1 in ledges:
        ledge_mask[y0:y1, x0:x1] = 255
    keep[(ledge_mask > 0) & plat] = 255
    keep[(ledge_mask > 0) & vine & (np.arange(h)[:, None] > 500)] = 255
    keep[bodies > 0] = 0
    keep[430:640, 350:560][vine[430:640, 350:560]] = 255
    keep[750:940, 1630:1770][crate[750:940, 1630:1770]] = 255

    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), 1)
    keep[bodies > 0] = 0
    keep = cv2.GaussianBlur(keep, (3, 3), 0)

    rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = keep
    return rgba, keep


def preview(bgr, rgba):
    canvas = bgr.copy()
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    tint = canvas.astype(np.float32)
    tint[:, :, 1] = np.minimum(255, tint[:, :, 1] + 40)
    canvas = (tint * alpha + canvas.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)
    return canvas


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for src_name, dst_name in (
        ("menu_background.png", "menu_background_front.png"),
        ("play_background.png", "play_background_front.png"),
    ):
        bgr = cv2.imread(str(DATA / src_name), cv2.IMREAD_COLOR)
        rgba, keep = make_front(bgr)
        cv2.imwrite(str(DATA / dst_name), rgba)
        cv2.imwrite(str(OUT / dst_name.replace(".png", "_preview.png")), preview(bgr, rgba))
        cv2.imwrite(str(OUT / dst_name.replace(".png", "_mask.png")), keep)
        print(dst_name, "opaque", int((keep > 20).sum()))


if __name__ == "__main__":
    main()
