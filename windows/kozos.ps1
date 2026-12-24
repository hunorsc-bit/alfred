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
