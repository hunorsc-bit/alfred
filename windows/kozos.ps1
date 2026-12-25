# Közös lépések a telepítőnek és a fejlesztői indítónak.
function Python-Keres {
    $jeloltek = @()
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) { try { $jeloltek += & $py.Source -3 -c 'import sys; print(sys.executable)' 2>$null } catch { } }
    $jeloltek += Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python3*\python.exe') -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | ForEach-Object FullName
    # A WindowsApps mappában lévő python.exe csak az áruházat nyitja meg, az nem jó.
    $jeloltek += Get-Command python -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*WindowsApps*' } | ForEach-Object Source
    foreach ($j in $jeloltek) {
        if (-not $j) { continue }
        try {
            & $j -c 'import sys, sqlite3; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>$null
            if ($LASTEXITCODE -eq 0) { return $j }
        } catch { }
    }
    return $null
}

function Winget-Telepit([string]$azonosito, [string]$nev) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { throw "A winget nem érhető el. Telepítsd kézzel: $nev" }
    & winget install --id $azonosito --exact --accept-source-agreements --accept-package-agreements
    if ($LASTEXITCODE -ne 0) { Write-Warning "$nev telepítése nem sikerült ($LASTEXITCODE)." }
    # Az új programok útvonala a mostani ablakban még nem látszik.
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

# Az Ollama helyi szolgáltatása. Telepítés után nem mindig indul el magától, és amíg nem fut, az ollama parancs hibát ír.
function Ollama-Modellek([string]$Cim = 'http://127.0.0.1:11434') {
    try { return @((Invoke-RestMethod "$Cim/api/tags" -TimeoutSec 3).models | ForEach-Object { $_.name }) } catch { return $null }
}

function Ollama-Indit([int]$Var = 40, [string]$Cim = 'http://127.0.0.1:11434') {
    $m = Ollama-Modellek $Cim
    if ($null -ne $m) { return ,$m }
    $app = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama app.exe'
    try {
        if (Test-Path $app) { Start-Process $app | Out-Null }
        elseif (Get-Command ollama -ErrorAction SilentlyContinue) { Start-Process ollama -ArgumentList 'serve' -WindowStyle Hidden | Out-Null }
        else { return $null }
    } catch { return $null }
    for ($i = 0; $i -lt $Var; $i++) {
        Start-Sleep -Seconds 1
        $m = Ollama-Modellek $Cim
        if ($null -ne $m) { return ,$m }
    }
    return $null
}

# A fejlesztői másolat a fő ág legújabb állapotára áll, ha nincs benne félbehagyott munka.
# A 0.9.1-ig készült másolatok az uj-alfred ágon állnak, az pedig már nem frissül.
function Fejleszto-Frissit {
    if (& git status --porcelain) { Write-Host 'A másolatban félbehagyott módosítás van, ezért most nem frissítem.'; return }
    & git fetch --quiet origin
    if ($LASTEXITCODE -ne 0) { Write-Warning 'A GitHub most nem érhető el, a meglévő másolattal megyünk tovább.'; return }
    if ((& git rev-parse --abbrev-ref HEAD) -eq 'uj-alfred' -and -not (& git log --oneline 'origin/main..HEAD')) { & git checkout --quiet main }
    & git merge --quiet --ff-only '@{upstream}'
    if ($LASTEXITCODE -ne 0) { Write-Warning 'A másolat eltér a GitHubon lévőtől. A Claude Code segít összefésülni.' }
}
