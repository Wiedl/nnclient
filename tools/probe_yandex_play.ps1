$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

$root = [System.Windows.Automation.AutomationElement]::RootElement
$wins = $root.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
$target = $null
foreach ($w in $wins) {
	if ($w.Current.Name -eq 'Яндекс.Музыка') { $target = $w; break }
}
if (-not $target) { Write-Output 'no window'; exit 1 }

$all = $target.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
Write-Output ("descendants=" + $all.Count)
$i = 0
foreach ($el in $all) {
	$n = $el.Current.Name
	if (-not $n) { continue }
	$ct = $el.Current.ControlType.ProgrammaticName
	Write-Output ("$ct | $n")
	$i++
	if ($i -ge 120) { break }
}
