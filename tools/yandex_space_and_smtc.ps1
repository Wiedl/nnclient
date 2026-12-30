$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class YmSpace {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
  [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT lpPoint);
  public struct POINT { public int X; public int Y; }
}
"@

$hwnd = [IntPtr]::Zero
Get-Process | Where-Object { $_.ProcessName -eq 'Яндекс Музыка' -and $_.MainWindowHandle -ne 0 } | ForEach-Object { $hwnd = $_.MainWindowHandle }
$fg = [YmSpace]::GetForegroundWindow()
$pidDummy = 0
$fgThread = [YmSpace]::GetWindowThreadProcessId($fg, [ref]$pidDummy)
$targetThread = [YmSpace]::GetWindowThreadProcessId($hwnd, [ref]$pidDummy)
$curThread = [YmSpace]::GetCurrentThreadId()
[void][YmSpace]::AttachThreadInput($curThread, $fgThread, $true)
[void][YmSpace]::AttachThreadInput($curThread, $targetThread, $true)
[void][YmSpace]::ShowWindow($hwnd, 9)
[void][YmSpace]::BringWindowToTop($hwnd)
[void][YmSpace]::SetForegroundWindow($hwnd)
Start-Sleep -Milliseconds 400
Write-Output ("fg=" + [YmSpace]::GetForegroundWindow() + " target=" + $hwnd)
[YmSpace]::keybd_event(0x20, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 50
[YmSpace]::keybd_event(0x20, 0, 2, [UIntPtr]::Zero)
Start-Sleep -Seconds 3

try {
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
	$sessions = $mgr.GetSessions()
	Write-Output ("sessions=" + @($sessions).Count)
	foreach ($s in $sessions) {
		$props = Await ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
		$info = $s.GetPlaybackInfo()
		Write-Output ("app=" + $s.SourceAppUserModelId)
		Write-Output ("title=" + $props.Title)
		Write-Output ("artist=" + $props.Artist)
		Write-Output ("status=" + $info.PlaybackStatus)
		Write-Output ("next=" + $info.Controls.IsNextEnabled + " prev=" + $info.Controls.IsPreviousEnabled)
	}
} catch {
	Write-Output ("smtc_error=" + $_.Exception.Message)
}
