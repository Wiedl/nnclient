$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class YmAcc {
  [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr hWnd, EnumProc lpEnumFunc, IntPtr lParam);
  public delegate bool EnumProc(IntPtr hWnd, IntPtr lParam);
}
"@

$hwnd = [IntPtr]::Zero
$procId = 0
Get-Process | Where-Object { $_.ProcessName -eq 'Яндекс Музыка' -and $_.MainWindowHandle -ne 0 } | ForEach-Object {
	$hwnd = $_.MainWindowHandle
	$procId = $_.Id
}
Write-Output ("hwnd=" + $hwnd + " pid=" + $procId)
# WM_GETOBJECT / OBJID_CLIENT to wake Chromium accessibility
[void][YmAcc]::SendMessage($hwnd, 0x003D, [IntPtr]::Zero, [IntPtr]1)
Start-Sleep -Milliseconds 800

$root = [System.Windows.Automation.AutomationElement]::RootElement
$cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ProcessIdProperty, $procId)
$wins = $root.FindAll([System.Windows.Automation.TreeScope]::Children, $cond)
Write-Output ("uia_windows=" + $wins.Count)
foreach ($w in $wins) {
	Write-Output ("win='" + $w.Current.Name + "' class=" + $w.Current.ClassName)
	$all = $w.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
	Write-Output ("descendants=" + $all.Count)
	$shown = 0
	foreach ($el in $all) {
		$n = $el.Current.Name
		if (-not $n) { continue }
		$ct = $el.Current.ControlType.ProgrammaticName
		Write-Output ("el=" + $ct + " name=" + $n)
		$shown++
		if ($shown -ge 120) { break }
	}
}
