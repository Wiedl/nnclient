$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

$root = [System.Windows.Automation.AutomationElement]::RootElement
$wins = $root.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
foreach ($w in $wins) {
	$name = $w.Current.Name
	if ($name -notmatch 'Музык|Music|Яндекс') { continue }
	Write-Output ("win='" + $name + "' class=" + $w.Current.ClassName + " pid=" + $w.Current.ProcessId)
	$all = $w.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
	Write-Output ("descendants=" + $all.Count)
	$shown = 0
	foreach ($el in $all) {
		$n = $el.Current.Name
		$ct = $el.Current.ControlType.ProgrammaticName
		if (-not $n) { continue }
		if ($n -match 'Нрав|Like|лайк|След|Пред|Next|Prev|песн|трек|Play|Пауз|Pause' -or $ct -match 'Button') {
			Write-Output ("el=" + $ct + " name=" + $n)
			$shown++
			if ($shown -ge 80) { break }
		}
	}
}
