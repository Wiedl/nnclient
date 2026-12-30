$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime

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
Write-Output ("sessions=" + $sessions.Count)
foreach ($s in $sessions) {
	$props = Await ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
	$info = $s.GetPlaybackInfo()
	Write-Output ("app=" + $s.SourceAppUserModelId)
	Write-Output ("title=" + $props.Title)
	Write-Output ("artist=" + $props.Artist)
	Write-Output ("status=" + $info.PlaybackStatus)
	Write-Output ("next=" + $info.Controls.IsNextEnabled + " prev=" + $info.Controls.IsPreviousEnabled)
}

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
$cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ProcessIdProperty, (Get-Process Y.Music | Select-Object -First 1).Id)
$wins = $root.FindAll([System.Windows.Automation.TreeScope]::Children, $cond)
Write-Output ("uia_windows=" + $wins.Count)
foreach ($w in $wins) {
	Write-Output ("win=" + $w.Current.Name + " class=" + $w.Current.ClassName)
	$buttons = $w.FindAll([System.Windows.Automation.TreeScope]::Descendants, (New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)))
	Write-Output ("buttons=" + $buttons.Count)
	foreach ($b in $buttons) {
		$name = $b.Current.Name
		if ($name) { Write-Output ("btn=" + $name) }
	}
}
