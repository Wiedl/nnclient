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
$playOk = Await ($target.TryPlayAsync()) ([bool])
Write-Output ("play=" + $playOk)
Start-Sleep -Milliseconds 800
$props = Await ($target.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
Write-Output ("title=" + $props.Title + " artist=" + $props.Artist)
Write-Output ("status=" + $target.GetPlaybackInfo().PlaybackStatus)
$prevPos = $null
for ($i = 0; $i -lt 16; $i++) {
	$tl = $target.GetTimelineProperties()
	$posMs = [int64]($tl.Position.TotalMilliseconds)
	$endMs = [int64]($tl.EndTime.TotalMilliseconds)
	$delta = if ($null -eq $prevPos) { 0 } else { $posMs - $prevPos }
	$ageMs = [int64](([datetime]::Now - $tl.LastUpdatedTime.LocalDateTime).TotalMilliseconds)
	Write-Output ("i=" + $i + " posMs=" + $posMs + " endMs=" + $endMs + " dPos=" + $delta + " ageMs=" + $ageMs + " status=" + $target.GetPlaybackInfo().PlaybackStatus)
	$prevPos = $posMs
	Start-Sleep -Milliseconds 350
}
