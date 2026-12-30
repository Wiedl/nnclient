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
$target = $null
foreach ($s in $mgr.GetSessions()) {
	if ($s.SourceAppUserModelId -eq 'ru.yandex.desktop.music') { $target = $s }
}
if (-not $target) { Write-Output 'no_yandex_session'; exit 0 }
$ok = Await ($target.TrySkipNextAsync()) ([bool])
Write-Output ("skip_next=" + $ok)
Start-Sleep -Seconds 2
$props = Await ($target.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
$info = $target.GetPlaybackInfo()
Write-Output ("title=" + $props.Title)
Write-Output ("artist=" + $props.Artist)
Write-Output ("status=" + $info.PlaybackStatus)
