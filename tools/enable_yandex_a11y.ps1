$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class YmA11y {
  [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
  public const uint SPI_SETSCREENREADER = 0x0047;
  public const uint SPI_GETSCREENREADER = 0x0046;
}
"@
[void][YmA11y]::SystemParametersInfo(0x0047, 1, [IntPtr]::Zero, 0)
$hwnd = [IntPtr]::Zero
$procId = 0
Get-Process | Where-Object { $_.ProcessName -eq 'Яндекс Музыка' -and $_.MainWindowHandle -ne 0 } | ForEach-Object {
	$hwnd = $_.MainWindowHandle
	$procId = $_.Id
}
[void][YmA11y]::SendMessage($hwnd, 0x003D, [IntPtr]::Zero, [IntPtr]1)
Start-Sleep -Seconds 2
$root = [System.Windows.Automation.AutomationElement]::RootElement
$cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ProcessIdProperty, $procId)
$wins = $root.FindAll([System.Windows.Automation.TreeScope]::Children, $cond)
Write-Output ("uia_windows=" + $wins.Count)
foreach ($w in $wins) {
	$all = $w.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
	Write-Output ("descendants=" + $all.Count)
	$shown = 0
	foreach ($el in $all) {
		$n = $el.Current.Name
		if (-not $n) { continue }
		Write-Output ("el=" + $el.Current.ControlType.ProgrammaticName + " name=" + $n)
		$shown++
		if ($shown -ge 150) { break }
	}
}
