$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class YmClick {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, UIntPtr dwExtraInfo);
  public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
}
"@

$hwnd = [IntPtr]::Zero
Get-Process | Where-Object { $_.MainWindowTitle -like 'Яндекс Музыка*' } | ForEach-Object { if ($_.MainWindowHandle -ne 0) { $hwnd = $_.MainWindowHandle } }
Write-Output ("hwnd=" + $hwnd)
[void][YmClick]::ShowWindow($hwnd, 9)
[void][YmClick]::SetForegroundWindow($hwnd)
Start-Sleep -Milliseconds 300
$r = New-Object YmClick+RECT
[void][YmClick]::GetWindowRect($hwnd, [ref]$r)
# Play button is near the lower center of the 1280x800 Yandex Music window.
$x = $r.Left + [int](($r.Right - $r.Left) * 0.50)
$y = $r.Top + [int](($r.Bottom - $r.Top) * 0.875)
Write-Output ("click=" + $x + "," + $y)
[void][YmClick]::SetCursorPos($x, $y)
Start-Sleep -Milliseconds 150
[YmClick]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 40
[YmClick]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Seconds 2

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
	$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function Await($WinRtTask, $ResultType) {
	$asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
	$netTask = $asTask.Invoke($null, @($WinRtTask))
	$netTask.Wait(-1) | Out-Null
	$netTask.Result
}
[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType = WindowsRuntime] | Out-Null
$mgr = Await ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
Write-Output ("sessions=" + $mgr.GetSessions().Count)
foreach ($s in $mgr.GetSessions()) {
	$props = Await ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
	$info = $s.GetPlaybackInfo()
	Write-Output ("app=" + $s.SourceAppUserModelId)
	Write-Output ("title=" + $props.Title)
	Write-Output ("artist=" + $props.Artist)
	Write-Output ("status=" + $info.PlaybackStatus)
	Write-Output ("next=" + $info.Controls.IsNextEnabled + " prev=" + $info.Controls.IsPreviousEnabled)
}
