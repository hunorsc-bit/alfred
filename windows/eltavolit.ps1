# Eltávolítja Alfréd programját és parancsikonjait. Az adataid (teendők, mentések) megmaradnak.
$ErrorActionPreference = 'Stop'
$Cel = Join-Path $env:LOCALAPPDATA 'Programs\AlfredMag'
$ikon = Join-Path ([Environment]::GetFolderPath('Startup')) 'Alfréd.lnk'
$startmenu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Alfréd.lnk'
if (Test-Path $ikon) {
    $python = (New-Object -ComObject WScript.Shell).CreateShortcut($ikon).TargetPath -replace 'pythonw\.exe$', 'python.exe'
    if (Test-Path (Join-Path $Cel 'alfred')) {
        Push-Location $Cel
        try { & $python -m alfred --leallit } finally { Pop-Location }
    }
}
foreach ($ut in $ikon, $startmenu) { if (Test-Path $ut) { Remove-Item $ut } }
if (Test-Path (Join-Path $Cel 'alfred')) { Remove-Item (Join-Path $Cel 'alfred') -Recurse -Force }
Write-Host "Alfréd eltávolítva. Az adataid itt maradtak: $(Join-Path $env:LOCALAPPDATA 'AlfredMag')"
