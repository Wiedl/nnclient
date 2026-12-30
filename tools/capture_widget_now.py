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


def main():
    hwnd = find_ddnet()
    if not hwnd:
        raise SystemExit("no ddnet")
    img1 = capture_print(hwnd)
    cv2.imwrite(str(OUT / "widget_v2_a.png"), img1)
    crop1 = img1[20:120, 700:1220]
    cv2.imwrite(str(OUT / "widget_v2_a_crop.png"), crop1)
    time.sleep(0.8)
    img2 = capture_print(hwnd)
    cv2.imwrite(str(OUT / "widget_v2_b.png"), img2)
    crop2 = img2[20:120, 700:1220]
    cv2.imwrite(str(OUT / "widget_v2_b_crop.png"), crop2)
    diff = float(np.abs(crop1.astype(np.int16) - crop2.astype(np.int16)).mean())
    print("shape", img1.shape[1], img1.shape[0], "mean", float(img1.mean()), "crop_diff", diff)


if __name__ == "__main__":
    main()
