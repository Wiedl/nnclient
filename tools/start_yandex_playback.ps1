$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class YmWin {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern IntPtr FindWindow(string lpClassName, string lpWindowName);
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
}
"@

$hwnd = [YmWin]::FindWindow('Chrome_WidgetWin_1', 'Яндекс Музыка — собираем музыку для вас')
if ($hwnd -eq [IntPtr]::Zero) {
	Get-Process | Where-Object { $_.MainWindowTitle -like 'Яндекс Музыка*' } | ForEach-Object { $hwnd = $_.MainWindowHandle }
}
Write-Output ("hwnd=" + $hwnd)
if ($hwnd -ne [IntPtr]::Zero) {
	[void][YmWin]::ShowWindow($hwnd, 9)
	[void][YmWin]::SetForegroundWindow($hwnd)
	Start-Sleep -Milliseconds 400
	# K is play/pause in Yandex Music
	[YmWin]::keybd_event(0x4B, 0, 0, [UIntPtr]::Zero)
	Start-Sleep -Milliseconds 50
	[YmWin]::keybd_event(0x4B, 0, 2, [UIntPtr]::Zero)
	Start-Sleep -Seconds 2
}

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
