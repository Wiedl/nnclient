$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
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
