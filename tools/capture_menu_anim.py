import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import cv2
import numpy as np

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
SRCCOPY = 0x00CC0020
PW_RENDERFULLCONTENT = 2
HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_SHOWWINDOW = 0x0040

OUT = Path(r"D:\NNclient\tools\scene_shots")
OUT.mkdir(parents=True, exist_ok=True)


def find_ddnet():
    hwnd = user32.FindWindowW(None, "DDNet Client")
    if hwnd:
        return hwnd
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def enum_proc(handle, _):
        length = user32.GetWindowTextLengthW(handle)
        if length:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(handle, buf, length + 1)
            if "DDNet" in buf.value:
                found.append(handle)
        return True

    user32.EnumWindows(enum_proc, 0)
    return found[0] if found else 0


def dibits(mem_dc, bmp, w, h):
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
    return np.frombuffer(buf, dtype=np.uint8).reshape(h, w, 4)[:, :, :3].copy()


def capture_print(hwnd):
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    w, h = rect.right - rect.left, rect.bottom - rect.top
    hwnd_dc = user32.GetDC(hwnd)
    mem_dc = gdi32.CreateCompatibleDC(hwnd_dc)
    bmp = gdi32.CreateCompatibleBitmap(hwnd_dc, w, h)
    gdi32.SelectObject(mem_dc, bmp)
    user32.PrintWindow(hwnd, mem_dc, PW_RENDERFULLCONTENT)
    img = dibits(mem_dc, bmp, w, h)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem_dc)
    user32.ReleaseDC(hwnd, hwnd_dc)
    return img


def capture_screen(hwnd):
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    pt = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    w, h = rect.right - rect.left, rect.bottom - rect.top
    screen_dc = user32.GetDC(0)
    mem_dc = gdi32.CreateCompatibleDC(screen_dc)
    bmp = gdi32.CreateCompatibleBitmap(screen_dc, w, h)
    gdi32.SelectObject(mem_dc, bmp)
    gdi32.BitBlt(mem_dc, 0, 0, w, h, screen_dc, pt.x, pt.y, SRCCOPY)
    img = dibits(mem_dc, bmp, w, h)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem_dc)
    user32.ReleaseDC(0, screen_dc)
    return img


def looks_like_menu(img):
    # Menu sky is purple-blue; YouTube is dark. Sample top-left logo area.
    patch = img[40:120, 40:220]
    return float(patch[:, :, 0].mean()) > 80 and float(patch.mean()) > 70


def main():
    hwnd = find_ddnet()
    if not hwnd:
        raise SystemExit("DDNet window not found")
    user32.ShowWindow(hwnd, 9)
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.8)

    frames = []
    for i in range(12):
        img = capture_screen(hwnd)
        method = "screen"
        if not looks_like_menu(img):
            img = capture_print(hwnd)
            method = "print"
        path = OUT / f"verify_{i}.png"
        cv2.imwrite(str(path), img)
        frames.append(img)
        print("saved", path.name, method, "menu" if looks_like_menu(img) else "other", "mean", float(img.mean()))
        time.sleep(0.4)

    user32.SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)

    regions = {
        "pink": (38, 276, 178, 422),
        "blue": (226, 382, 358, 518),
        "purple": (420, 468, 538, 622),
        "yellow": (36, 668, 198, 822),
        "black": (468, 788, 596, 932),
        "white": (1708, 218, 1872, 378),
        "pink_right": (1552, 542, 1708, 698),
        "green": (1708, 748, 1858, 928),
        "gray": (1458, 970, 1660, 1080),
    }
    for i in range(1, len(frames)):
        print("frame", i, "diff", float(np.abs(frames[i].astype(np.int16) - frames[0].astype(np.int16)).mean()))
        for name, (x0, y0, x1, y1) in regions.items():
            rd = np.abs(frames[i][y0:y1, x0:x1].astype(np.int16) - frames[0][y0:y1, x0:x1].astype(np.int16)).mean()
            print(" ", name, float(rd))


if __name__ == "__main__":
    main()
