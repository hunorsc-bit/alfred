# Alfréd telepítése a bejelentkezett felhasználónak. Rendszergazdai jog nem kell.
# -Proba: kérdés és külső letöltés nélkül, csak a program másolása és ellenőrzése.
# -Minden: egyenként nem kérdez, mindent telepít, ami az induláshoz kell (a régi Alfréd törlését azért megkérdezi).
# -Frissites: kérdés és letöltés nélkül lecseréli a programot erre a változatra, és újraindítja. A szokásos frissítés az alkalmazásból megy (frissit.ps1).
param([switch]$Proba, [switch]$Frissites, [switch]$Minden, [string]$Cel = (Join-Path $env:LOCALAPPDATA 'Programs\AlfredMag'))
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }
$Port = 8790
$Modell = 'qwen3.5:4b'
$Forras = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'kozos.ps1')

function Lepes([string]$szoveg) { Write-Host "`n$szoveg" -ForegroundColor Cyan }

function Igen([string]$kerdes, [switch]$MindigKerdez) {
    if ($Proba -or $Frissites) { return $false }
    if ($script:Minden -and -not $MindigKerdez) { Write-Host "$kerdes igen"; return $true }
    return (Read-Host "$kerdes (i/n)") -match '^\s*i'
}

# A nem kötelező lépés hibája nem állítja meg a telepítést: a végén kiírjuk, mit kell kézzel pótolni.
$script:Gondok = @()
function Opcio([string]$nev, [scriptblock]$teendo) {
    try { & $teendo } catch { $script:Gondok += "${nev}: $($_.Exception.Message)"; Write-Warning "${nev}: $($_.Exception.Message)" }
}

if (-not ($Proba -or $Frissites -or $Minden)) {
    Write-Host 'Alfréd telepítése' -ForegroundColor Cyan
    Write-Host 'Mindent telepíthetek egyben: Python, Alfréd, Ollama a helyi modellel (kb. 3,4 GB), magyar hang (kb. 270 MB), Claude Code, Tailscale a telefonhoz.'
    $script:Minden = (Read-Host 'Mindent telepítsek, egyenként kérdezés nélkül? (i/n)') -match '^\s*i'
}

Lepes '0. Régi Alfréd'
$regiNyom = @('C:\Alfred', (Join-Path $env:APPDATA 'Alfred'), (Join-Path $env:LOCALAPPDATA 'Alfred')) | Where-Object { Test-Path $_ }
if (-not $regiNyom) { Write-Host 'Nincs régi Alfréd ezen a gépen.' }
elseif ($Proba -or $Frissites) { & (Join-Path $PSScriptRoot 'regi-torles.ps1') -Proba }
elseif (Igen 'Megvan a régi Alfréd (C:\Alfred). Eltávolítsam? Előtte a régi adatairól mentés készül a Dokumentumokba.' -MindigKerdez) {
    & (Join-Path $PSScriptRoot 'regi-torles.ps1') -Igen
} else { Write-Host 'A régi Alfréd marad. Később a regi-torles.cmd távolítja el.' }

Lepes '1. Python'
$Python = Python-Keres
if (-not $Python -and -not $Proba -and -not $Frissites) {
    Winget-Telepit 'Python.Python.3.13' 'Python'
    $Python = Python-Keres
}
if (-not $Python) { throw 'Python 3.11 vagy újabb kell. Telepítsd innen: https://www.python.org/downloads/, és indítsd újra a telepítőt.' }
Write-Host "Rendben: $Python"

Lepes '2. Alfréd'
if (Test-Path (Join-Path $Cel 'alfred')) {
    Push-Location $Cel
    try {
        & $Python -m alfred --leallit
        if ($LASTEXITCODE -ne 0) { throw 'A futó Alfréd nem állt le. Zárd be a Feladatkezelőben (pythonw.exe), és próbáld újra.' }
        & $Python -m alfred --mentes
    } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw 'A mostani adatról nem sikerült mentést készíteni, ezért nem frissítek.' }
    Remove-Item (Join-Path $Cel 'alfred') -Recurse -Force
}
New-Item -ItemType Directory -Force $Cel | Out-Null
Copy-Item (Join-Path $Forras 'alfred') $Cel -Recurse -Force
Copy-Item (Join-Path $PSScriptRoot 'eltavolit.ps1') $Cel -Force
# a frissítő és a visszaállás szkriptje a program mellett is ott van
New-Item -ItemType Directory -Force (Join-Path $Cel 'windows') | Out-Null
foreach ($f in 'frissit.ps1', 'eltavolit.ps1', 'regi-torles.ps1') { Copy-Item (Join-Path $PSScriptRoot $f) (Join-Path $Cel 'windows') -Force }
Push-Location $Cel
try { & $Python -m alfred --verzio } finally { Pop-Location }
if ($LASTEXITCODE -ne 0) { throw 'Alfréd nem indul el.' }
Write-Host "A program helye: $Cel"
if ($Proba) { Write-Host 'Próba kész.'; exit 0 }

Lepes '3. Automatikus indulás'
$Pythonw = Join-Path (Split-Path $Python) 'pythonw.exe'
if (-not (Test-Path $Pythonw)) { $Pythonw = $Python }
$hej = New-Object -ComObject WScript.Shell
$parancsikonok = @{
    (Join-Path ([Environment]::GetFolderPath('Startup')) 'Alfréd.lnk')  = '-m alfred --felugyelt'
    (Join-Path ([Environment]::GetFolderPath('Programs')) 'Alfréd.lnk') = '-m alfred --felugyelt --megnyit'
}
foreach ($ut in $parancsikonok.Keys) {
    $ikon = $hej.CreateShortcut($ut)
    $ikon.TargetPath = $Pythonw
    $ikon.Arguments = $parancsikonok[$ut]
    $ikon.WorkingDirectory = $Cel
    $ikon.Save()
}
Write-Host 'Bejelentkezéskor magától elindul. A Start menüben is ott van.'

if (-not $Frissites) {
Lepes '4. Helyi modell (Ollama)'
Opcio 'Ollama' {
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        if (Igen 'Telepítsem az Ollamát? Ez fut internet nélkül is.') { Winget-Telepit 'Ollama.Ollama' 'Ollama' }
    }
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { if (-not ($Proba -or $Frissites)) { throw 'nincs telepítve. Innen telepítheted: https://ollama.com/download' }; return }
    Write-Host 'Elindítom az Ollamát...'
    $modellek = Ollama-Indit
    if ($null -eq $modellek) { throw 'nem indult el. Indítsd el a Start menüből, majd futtasd újra a telepítőt. Alfréd enélkül is elindul.' }
    if ($modellek -contains $Modell -or $modellek -contains "${Modell}:latest") { Write-Host "Rendben: a $Modell modell megvan."; return }
    if (Igen "Letöltsem a $Modell modellt? Kb. 3,4 GB.") {
        # Az ollama a letöltés állását hibakimenetre írja; a Windows PowerShell ezt ne vegye hibának.
        $regiHiba = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
        try { & ollama pull $Modell } finally { $ErrorActionPreference = $regiHiba }
        if ($LASTEXITCODE -ne 0) { throw "a modell letöltése nem sikerült. Később: ollama pull $Modell" }
    }
}

Lepes '5. Magyar hang'
Opcio 'Magyar hang' {
    if (Igen 'Letöltsem a magyar beszédfelismerőt? Kb. 270 MB. A gépen fut, a hangod nem megy ki.') {
        Push-Location $Cel
        try { & $Python -m alfred --hang gyors } finally { Pop-Location }
        if ($LASTEXITCODE -ne 0) { throw 'a letöltés nem sikerült. Később a Beállításoknál, a Hang résznél töltheted le.' }
    }
}

Lepes '6. Claude'
Opcio 'Claude Code' {
    if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
        if (Igen 'Telepítsem a Claude Code-ot? Ehhez Pro vagy nagyobb Claude-előfizetés kell.') { Winget-Telepit 'Anthropic.ClaudeCode' 'Claude Code' }
    }
    if (Get-Command claude -ErrorAction SilentlyContinue) { $script:ClaudeBelepes = $true; Write-Host 'Telepítve. A belépés a végén jön.' }
}
}

Lepes '7. Indítás'
Start-Process $Pythonw -ArgumentList '-m', 'alfred', '--felugyelt', '--megnyit' -WorkingDirectory $Cel
Write-Host "A böngészőben megnyílik: http://localhost:$Port. Ott add meg az első PIN-t."
if ($Frissites) { Write-Host "`nKész, az új változat fut." -ForegroundColor Green; exit 0 }

Lepes '8. Telefon (Tailscale)'
Opcio 'Tailscale' {
    if (-not (Get-Command tailscale -ErrorAction SilentlyContinue)) {
        if (Igen 'Telepítsem a Tailscale-t? Ezzel éred el Alfrédot az iPhone-odról, a saját zárt hálózatodon.') { Winget-Telepit 'tailscale.tailscale' 'Tailscale' }
    }
    if (-not (Get-Command tailscale -ErrorAction SilentlyContinue)) { throw 'nincs telepítve. Innen telepítheted: https://tailscale.com/download/windows, utána futtasd újra a telepítőt.' }
    $regiHiba = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try {
        & tailscale status *> $null
        if ($LASTEXITCODE -ne 0) {
            Write-Host 'Lépj be a Tailscale-be a megnyíló böngészőben (ugyanazzal a fiókkal, mint az iPhone-on).'
            & tailscale up
        }
        if (Igen 'Elérhető legyen Alfréd az iPhone-odról, a saját Tailscale-hálózatodon belül?') {
            & tailscale serve --bg $Port
            if ($LASTEXITCODE -ne 0) { throw 'a megosztás nem sikerült. Nézd meg, be vagy-e lépve a Tailscale-be, és futtasd újra a telepítőt.' }
            & tailscale serve status
            Write-Host 'Az itt látható https címet nyisd meg az iPhone-on, a Safariban, és add a Főképernyőhöz.'
        }
    } finally { $ErrorActionPreference = $regiHiba }
}

if ($script:ClaudeBelepes) {
    Lepes '9. Belépés a Claude-ba'
    Write-Host 'Ha még nem léptél be: nyiss egy új ablakot (Start, cmd), írd be, hogy claude, és kövesd a böngészőt. Ezt csak egyszer kell.'
}

if ($script:Gondok.Count) {
    Write-Host "`nKész, de ezeket kézzel kell pótolni:" -ForegroundColor Yellow
    $script:Gondok | ForEach-Object { Write-Host " - $_" -ForegroundColor Yellow }
    Write-Host 'Alfréd ettől függetlenül fut. A hiányzó részhez elég újra elindítani a telepites.cmd fájlt.'
    $global:LASTEXITCODE = 0
    exit 0
}
Write-Host "`nKész." -ForegroundColor Green
