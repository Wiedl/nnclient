$ErrorActionPreference = 'Continue'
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
for ($i = 0; $i -lt 12; $i++) {
	$target = $null
	foreach ($s in $mgr.GetSessions()) {
		if ($s.SourceAppUserModelId -eq 'ru.yandex.desktop.music') { $target = $s }
	}
	if (-not $target) { Write-Output 'no_yandex'; break }
	$props = Await ($target.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
	$label = ($props.Title + ' — ' + $props.Artist)
	Write-Output ("try=" + $i + " label=" + $label + " len=" + $label.Length)
	if ($label.Length -ge 42) { break }
	[void](Await ($target.TrySkipNextAsync()) ([bool]))
	Start-Sleep -Seconds 2
}
