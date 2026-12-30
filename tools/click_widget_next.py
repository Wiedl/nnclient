import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import cv2
import numpy as np

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
gdi32 = ctypes.windll.gdi32
PW_RENDERFULLCONTENT = 2
OUT = Path(r"D:\NNclient\tools\scene_shots")

PUL = ctypes.POINTER(ctypes.c_ulong)


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", PUL),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("mi", MOUSEINPUT)]


def send_mouse(flags, dx=0, dy=0):
    extra = ctypes.c_ulong(0)
    inp = INPUT(type=0, mi=MOUSEINPUT(dx, dy, 0, flags, 0, ctypes.pointer(extra)))
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def find_ddnet():
    return user32.FindWindowW(None, "DDNet Client")


def focus(hwnd):
    fg = user32.GetForegroundWindow()
    pid = wintypes.DWORD()
    fg_thread = user32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
    target_thread = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    cur_thread = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(cur_thread, fg_thread, True)
    user32.AttachThreadInput(cur_thread, target_thread, True)
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    user32.AttachThreadInput(cur_thread, fg_thread, False)
    user32.AttachThreadInput(cur_thread, target_thread, False)
    time.sleep(0.3)
    print("fg", user32.GetForegroundWindow(), "target", hwnd)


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


def save(hwnd, name):
    img = capture_print(hwnd)
    cv2.imwrite(str(OUT / name), img)
    print("saved", name)


def main():
    hwnd = find_ddnet()
    focus(hwnd)
    # Move up toward the widget. Cursor starts around screen center after ESC.
    for _ in range(25):
        send_mouse(0x0001, 0, -30)
        time.sleep(0.015)
    time.sleep(0.2)
    save(hwnd, "widget_cursor_seek.png")
    # Nudge right onto the next button, then click.
    for _ in range(8):
        send_mouse(0x0001, 18, 0)
        time.sleep(0.015)
    time.sleep(0.15)
    save(hwnd, "widget_cursor_next.png")
    send_mouse(0x0002)
    time.sleep(0.05)
    send_mouse(0x0004)
    time.sleep(1.5)
    save(hwnd, "widget_after_next.png")


if __name__ == "__main__":
    main()
