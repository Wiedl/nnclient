import ctypes
import time
from ctypes import wintypes

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32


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
    time.sleep(0.4)
    print("fg", user32.GetForegroundWindow(), "target", hwnd)


def tap(vk):
    scan = user32.MapVirtualKeyW(vk, 0)
    user32.keybd_event(vk, scan, 0, 0)
    time.sleep(0.05)
    user32.keybd_event(vk, scan, 2, 0)


def main():
    hwnd = find_ddnet()
    if not hwnd:
        raise SystemExit("no ddnet")
    focus(hwnd)
    tap(0x52)  # R
    print("sent R")
    time.sleep(4)
    tap(0x4A)  # J
    print("sent J")
    time.sleep(4)


if __name__ == "__main__":
    main()
