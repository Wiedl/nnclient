$ErrorActionPreference = 'Continue'
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class YmK {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint uCode, uint uMapType);
}
"@
$hwnd = [IntPtr]::Zero
Get-Process | Where-Object { $_.ProcessName -eq 'Яндекс Музыка' -and $_.MainWindowHandle -ne 0 } | ForEach-Object { $hwnd = $_.MainWindowHandle }
$fg = [YmK]::GetForegroundWindow()
$pidDummy = 0
$fgThread = [YmK]::GetWindowThreadProcessId($fg, [ref]$pidDummy)
$targetThread = [YmK]::GetWindowThreadProcessId($hwnd, [ref]$pidDummy)
$curThread = [YmK]::GetCurrentThreadId()
[void][YmK]::AttachThreadInput($curThread, $fgThread, $true)
[void][YmK]::AttachThreadInput($curThread, $targetThread, $true)
[void][YmK]::ShowWindow($hwnd, 9)
[void][YmK]::BringWindowToTop($hwnd)
[void][YmK]::SetForegroundWindow($hwnd)
Start-Sleep -Milliseconds 400
Write-Output ("fg=" + [YmK]::GetForegroundWindow() + " target=" + $hwnd)
$scan = [YmK]::MapVirtualKey(0x4B, 0)
[YmK]::keybd_event(0x4B, [byte]$scan, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 40
[YmK]::keybd_event(0x4B, [byte]$scan, 2, [UIntPtr]::Zero)
Start-Sleep -Seconds 2
Write-Output "sent_k"
