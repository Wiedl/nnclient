$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class YmFocus {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, UIntPtr dwExtraInfo);
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
  public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
}
"@

$hwnd = [IntPtr]::Zero
Get-Process | Where-Object { $_.MainWindowTitle -like 'Яндекс Музыка*' } | ForEach-Object {
	if ($_.MainWindowHandle -ne 0) { $hwnd = $_.MainWindowHandle }
}
Write-Output ("hwnd=" + $hwnd)
$fg = [YmFocus]::GetForegroundWindow()
$pidDummy = 0
$fgThread = [YmFocus]::GetWindowThreadProcessId($fg, [ref]$pidDummy)
$targetThread = [YmFocus]::GetWindowThreadProcessId($hwnd, [ref]$pidDummy)
$curThread = [YmFocus]::GetCurrentThreadId()
[void][YmFocus]::AttachThreadInput($curThread, $fgThread, $true)
[void][YmFocus]::AttachThreadInput($curThread, $targetThread, $true)
[void][YmFocus]::ShowWindow($hwnd, 9)
[void][YmFocus]::BringWindowToTop($hwnd)
[void][YmFocus]::SetForegroundWindow($hwnd)
[void][YmFocus]::AttachThreadInput($curThread, $fgThread, $false)
[void][YmFocus]::AttachThreadInput($curThread, $targetThread, $false)
Start-Sleep -Milliseconds 500
Write-Output ("fg=" + [YmFocus]::GetForegroundWindow() + " target=" + $hwnd)

$rect = New-Object YmFocus+RECT
[void][YmFocus]::GetWindowRect($hwnd, [ref]$rect)
$w = $rect.Right - $rect.Left
$h = $rect.Bottom - $rect.Top
$cx = [int]($rect.Left + $w * 0.50)
$cy = [int]($rect.Top + $h * 0.875)
Write-Output ("rect=$($rect.Left),$($rect.Top) ${w}x${h} click=$cx,$cy")
[void][YmFocus]::SetCursorPos($cx, $cy)
Start-Sleep -Milliseconds 80
[YmFocus]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 40
[YmFocus]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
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
	Write-Output ("next=" + $info.Controls.IsNextEnabled + " prev=" + $info.Controls.IsPreviousEnabled + " play=" + $info.Controls.IsPlayEnabled + " pause=" + $info.Controls.IsPauseEnabled)
}
