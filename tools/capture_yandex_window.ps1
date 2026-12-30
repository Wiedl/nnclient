$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class CapWin {
  [DllImport("user32.dll")] public static extern IntPtr FindWindow(string c, string t);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
}
"@

$hwnd = [IntPtr]::Zero
Get-Process | Where-Object { $_.MainWindowTitle -like 'Яндекс Музыка*' } | ForEach-Object { if ($_.MainWindowHandle -ne 0) { $hwnd = $_.MainWindowHandle } }
Write-Output ("hwnd=" + $hwnd)
if ($hwnd -eq [IntPtr]::Zero) { exit 1 }
[void][CapWin]::ShowWindow($hwnd, 9)
[void][CapWin]::SetForegroundWindow($hwnd)
Start-Sleep -Milliseconds 400
$r = New-Object CapWin+RECT
[void][CapWin]::GetWindowRect($hwnd, [ref]$r)
$w = $r.Right - $r.Left
$h = $r.Bottom - $r.Top
Write-Output ("size=" + $w + "x" + $h + " at " + $r.Left + "," + $r.Top)
$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
[void][CapWin]::PrintWindow($hwnd, $hdc, 2)
$g.ReleaseHdc($hdc)
$g.Dispose()
$out = 'D:\NNclient\tools\scene_shots\yandex_music.png'
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
Write-Output ("saved=" + $out)
