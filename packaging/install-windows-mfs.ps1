# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 15:55 CET: Claude Opus 5.6: Adds the Start menu entry and the .mfs association
# 2026-12-22 17:08 CET: Claude Opus 5.6: Uses the MyFEM icon
# 2026-12-26 16:31 CET: Claude Opus 5.6: Opens IQ 100 files (.esw)

# Registers MyFEM for the current user; administrator rights are not needed.

$ErrorActionPreference = 'Stop'

$repository = Split-Path -Parent $PSScriptRoot
# uvw is uv without a console window.
$uvw = Get-Command uvw.exe -ErrorAction SilentlyContinue
if ($uvw) {
    $launcher = $uvw.Source
} else {
    # A terminal opened before the installation of uv does not find it yet.
    $launcher = Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Links\uvw.exe'
    if (-not (Test-Path -LiteralPath $launcher)) {
        throw 'uvw.exe was not found. Install uv and open a new terminal.'
    }
}
$icon = Join-Path $repository 'myfem\gui\icons\myfem.ico'
$arguments = "run --project `"$repository`" myfem"

$shortcutPath = Join-Path ([Environment]::GetFolderPath('Programs')) 'MyFEM.lnk'
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcutPath)
$shortcut.TargetPath = $launcher
$shortcut.Arguments = $arguments
$shortcut.WorkingDirectory = [Environment]::GetFolderPath('MyDocuments')
$shortcut.Description = 'Open and edit MyFEM command scripts'
$shortcut.IconLocation = "$icon,0"
$shortcut.Save()

$classes = 'HKCU:\Software\Classes'
$command = "$classes\MyFEM.mfs\shell\open\command"
foreach ($key in $command, "$classes\MyFEM.mfs\DefaultIcon", "$classes\.mfs\OpenWithProgids") {
    if (-not (Test-Path $key)) { New-Item -Path $key -Force | Out-Null }
}
Set-Item -Path "$classes\MyFEM.mfs" -Value 'MyFEM command script'
Set-Item -Path "$classes\MyFEM.mfs\DefaultIcon" -Value "`"$icon`",0"
Set-Item -Path $command -Value "`"$launcher`" $arguments `"%1`""
Set-Item -Path "$classes\.mfs" -Value 'MyFEM.mfs'
New-ItemProperty -Path "$classes\.mfs\OpenWithProgids" -Name 'MyFEM.mfs' -Value '' -Force | Out-Null

# MyFEM is an additional choice under "Open with" for IQ 100 files, which it imports.
# The program that opens them by double-click does not change.
$iq100 = "$classes\MyFEM.esw"
$iq100Open = "$iq100\shell\open"
foreach ($key in "$iq100Open\command", "$iq100\DefaultIcon", "$iq100\Application", "$classes\.esw\OpenWithProgids") {
    if (-not (Test-Path $key)) { New-Item -Path $key -Force | Out-Null }
}
Set-Item -Path $iq100 -Value 'IQ 100 frame'
Set-Item -Path "$iq100\DefaultIcon" -Value "`"$icon`",0"
Set-Item -Path "$iq100Open\command" -Value "`"$launcher`" $arguments `"%1`""
New-ItemProperty -Path "$classes\.esw\OpenWithProgids" -Name 'MyFEM.esw' -Value '' -Force | Out-Null
# Otherwise, Windows shows the name and icon of the launcher.
New-ItemProperty -Path $iq100Open -Name 'FriendlyAppName' -Value 'MyFEM' -Force | Out-Null
New-ItemProperty -Path "$iq100\Application" -Name 'ApplicationName' -Value 'MyFEM' -Force | Out-Null
New-ItemProperty -Path "$iq100\Application" -Name 'ApplicationIcon' -Value "$icon,0" -Force | Out-Null

# Tell Explorer that a file association has changed (SHCNE_ASSOCCHANGED).
$shell = Add-Type -Namespace MyFEM -Name Shell -PassThru -MemberDefinition @'
[DllImport("shell32.dll")]
public static extern void SHChangeNotify(int eventId, uint flags, IntPtr item1, IntPtr item2);
'@
$shell::SHChangeNotify(0x08000000, 0, [IntPtr]::Zero, [IntPtr]::Zero)

Write-Output "MyFEM is in the Start menu and associated with *.mfs. It is also offered under Open with for *.esw."
