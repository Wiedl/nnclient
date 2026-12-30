import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import cv2
import numpy as np

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
PW_RENDERFULLCONTENT = 2
OUT = Path(r"D:\NNclient\tools\scene_shots")


def find_ddnet():
    return user32.FindWindowW(None, "DDNet Client")


def capture_print(hwnd):
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    w, h = rect.right - rect.left, rect.bottom - rect.top
    hwnd_dc = user32.GetDC(hwnd)
    mem_dc = gdi32.CreateCompatibleDC(hwnd_dc)
    bmp = gdi32.CreateCompatibleBitmap(hwnd_dc, w, h)
    gdi32.SelectObject(mem_dc, bmp)
    user32.PrintWindow(hwnd, mem_dc, PW_RENDERFULLCONTENT)

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD),
            ("biWidth", wintypes.LONG),
            ("biHeight", wintypes.LONG),
            ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD),
            ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD),
            ("biXPelsPerMeter", wintypes.LONG),
            ("biYPelsPerMeter", wintypes.LONG),
            ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    bmi = BITMAPINFOHEADER()
    bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.biWidth = w
    bmi.biHeight = -h
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    buf = (ctypes.c_ubyte * (w * h * 4))()
    gdi32.GetDIBits(mem_dc, bmp, 0, h, buf, ctypes.byref(bmi), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem_dc)
    user32.ReleaseDC(hwnd, hwnd_dc)
    return np.frombuffer(buf, dtype=np.uint8).reshape(h, w, 4)[:, :, :3].copy()


def progress_head_x(crop):
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (12, 80, 140), (40, 255, 255))
    h, w = mask.shape
    band = mask[int(h * 0.55) :, :]
    ys, xs = np.where(band > 0)
    if len(xs) == 0:
        return None, 0
    return int(xs.max()), int(len(xs))


def main():
    hwnd = find_ddnet()
    if not hwnd:
        raise SystemExit("no ddnet")
    heads = []
    for i in range(6):
        img = capture_print(hwnd)
        crop = img[20:140, 680:1240]
        cv2.imwrite(str(OUT / f"progress_{i}.png"), crop)
        head, count = progress_head_x(crop)
        heads.append(head)
        print(f"i={i} head_x={head} yellow={count}")
        time.sleep(1.0)
    valid = [h for h in heads if h is not None]
    if len(valid) >= 2:
        print("delta", valid[-1] - valid[0], "monotonic", all(valid[i] <= valid[i + 1] + 2 for i in range(len(valid) - 1)))
    else:
        print("no_progress_pixels")


if __name__ == "__main__":
    main()
