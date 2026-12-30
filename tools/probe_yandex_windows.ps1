$ErrorActionPreference = 'Continue'
Get-Process | Where-Object { $_.ProcessName -match 'Yandex|Music|ApplicationFrame|Y.Music' } | Select-Object Id, ProcessName, MainWindowTitle | Format-Table -AutoSize

Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WinEnum {
  public delegate bool EnumProc(IntPtr hWnd, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc lpEnumFunc, IntPtr lParam);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
}
"@

$script:rows = @()
[WinEnum]::EnumWindows({
  param($h, $l)
  if (-not [WinEnum]::IsWindowVisible($h)) { return $true }
  $sb = New-Object System.Text.StringBuilder 512
  [void][WinEnum]::GetWindowText($h, $sb, $sb.Capacity)
  $title = $sb.ToString()
  if (-not $title) { return $true }
  $pid = 0
  [void][WinEnum]::GetWindowThreadProcessId($h, [ref]$pid)
  $p = Get-Process -Id $pid -ErrorAction SilentlyContinue
  $procName = if ($p) { $p.ProcessName } else { '?' }
  if ($title -match 'Музык|Music|Yandex|Яндекс' -or $procName -match 'Yandex|Music|ApplicationFrameHost|Y.Music') {
    $script:rows += [pscustomobject]@{Pid=$pid; Proc=$procName; Title=$title}
  }
  return $true
}, [IntPtr]::Zero) | Out-Null
$script:rows | Format-Table -AutoSize

Write-Output '--- Local Yandex ---'
Get-ChildItem 'C:\Users\wiedl\AppData\Local\Yandex' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name
Write-Output '--- Programs ---'
Get-ChildItem 'C:\Users\wiedl\AppData\Local\Programs' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name
Write-Output '--- Program Files ---'
Get-ChildItem 'C:\Program Files' -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'Yandex|Music' } | Select-Object -ExpandProperty Name
