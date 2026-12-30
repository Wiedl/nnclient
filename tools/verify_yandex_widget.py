import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import cv2

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
PW_RENDERFULLCONTENT = 2
OUT = Path(r"D:\NNclient\tools\scene_shots")
OUT.mkdir(parents=True, exist_ok=True)


def find_ddnet():
    hwnd = user32.FindWindowW(None, "DDNet Client")
    return hwnd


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
    import numpy as np

    img = np.frombuffer(buf, dtype=np.uint8).reshape(h, w, 4)[:, :, :3].copy()
    return img


def focus(hwnd):
    user32.ShowWindow(hwnd, 9)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.4)


def tap(vk):
    user32.keybd_event(vk, 0, 0, 0)
    time.sleep(0.04)
    user32.keybd_event(vk, 0, 2, 0)


def click(x, y):
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.05)
    user32.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.04)
    user32.mouse_event(0x0004, 0, 0, 0, 0)


def save(hwnd, name):
    img = capture_print(hwnd)
    path = OUT / name
    cv2.imwrite(str(path), img)
    print("saved", path, img.shape[1], img.shape[0], "mean", float(img.mean()))
    return img


def main():
    hwnd = 0
    for _ in range(30):
        hwnd = find_ddnet()
        if hwnd:
            break
        time.sleep(0.5)
    if not hwnd:
        raise SystemExit("DDNet window not found")
    focus(hwnd)
    time.sleep(1.5)
    save(hwnd, "widget_menu.png")
    tap(0x52)  # R start local server
    time.sleep(3.0)
    tap(0x4A)  # J join
    time.sleep(4.0)
    save(hwnd, "widget_ingame.png")
    tap(0x1B)  # ESC
    time.sleep(0.8)
    save(hwnd, "widget_esc.png")


if __name__ == "__main__":
    main()
