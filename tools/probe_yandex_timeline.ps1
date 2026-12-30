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
if (-not $target) { Write-Output 'no_yandex'; exit 0 }
$props = Await ($target.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
Write-Output ("title=" + $props.Title + " artist=" + $props.Artist)
Write-Output ("status=" + $target.GetPlaybackInfo().PlaybackStatus)
for ($i = 0; $i -lt 8; $i++) {
	$tl = $target.GetTimelineProperties()
	Write-Output ("i=" + $i + " start=" + $tl.StartTime + " end=" + $tl.EndTime + " pos=" + $tl.Position + " min=" + $tl.MinSeekTime + " max=" + $tl.MaxSeekTime + " updated=" + $tl.LastUpdatedTime.ToString("o"))
	Start-Sleep -Milliseconds 500
}
