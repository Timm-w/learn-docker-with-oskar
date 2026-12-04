# =========================================================================
#  Installerar Kursappen (Docker-kursen) som ett vanligt program med ikon
#  i Start-menyn och på skrivbordet.
#
#  Du behöver inte köra den här filen direkt. Dubbelklicka i stället på:
#    installera.cmd      installerar Kursappen (eller installerar om)
#    avinstallera.cmd    tar bort Kursappen
#
#  Kursappen körs med Python direkt från repomappen, så när läraren
#  uppdaterar den (git pull) startar den om av sig själv.
# =========================================================================
param([switch]$Avinstallera)

# Continue: felen från docker och python kontrolleras med $LASTEXITCODE i stället
$ErrorActionPreference = 'Continue'
$repo = Split-Path $PSScriptRoot -Parent
$app = Join-Path $repo 'verktyg\kursappen\app.py'
$namn = 'Kursappen Docker'
$genvagar = @(
    (Join-Path ([Environment]::GetFolderPath('Programs')) "$namn.lnk"),
    (Join-Path ([Environment]::GetFolderPath('Desktop')) "$namn.lnk")
)

function Stoppa-App {
    try {
        Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:5283/api/stang' -TimeoutSec 3 | Out-Null
        Write-Host "Stänger $namn som är igång ..."
        Start-Sleep -Seconds 1
    } catch {
        # inte igång
    }
}

Write-Host ""
if ($Avinstallera) {
    Stoppa-App
    $genvagar | Where-Object { Test-Path $_ } | Remove-Item
    Write-Host "$namn är avinstallerad. Dina filer och commits påverkas inte." -ForegroundColor Green
    exit 0
}

# 1. Finns Python 3.10 eller senare?
$python = $null
foreach ($kandidat in @(@('py', '-3'), @('python'), @('python3'))) {
    if (-not (Get-Command $kandidat[0] -ErrorAction SilentlyContinue)) { continue }
    try {
        $argument = @($kandidat | Select-Object -Skip 1) + @('-c', 'import sys; print(sys.executable if sys.version_info >= (3, 10) else "")')
        $sokvag = (& $kandidat[0] @argument 2>$null | Select-Object -Last 1)
        if ($sokvag -and (Test-Path $sokvag)) { $python = $sokvag; break }
    } catch {
        # t.ex. Microsoft Store-genvägen som inte är riktig Python
    }
}
if (-not $python) {
    Write-Host "Hittar inte Python 3.10 eller senare. Installera Python först:" -ForegroundColor Red
    Write-Host "  winget install Python.Python.3.13"
    Write-Host "eller från python.org (kryssa i 'Add python.exe to PATH'). Starta sedan om PowerShell och kör installera.cmd igen."
    exit 1
}
$pythonw = Join-Path (Split-Path $python) 'pythonw.exe'
if (-not (Test-Path $pythonw)) { $pythonw = $python }
Write-Host "Python: $python"

# 2. Är Docker igång?
docker version --format '{{.Server.Version}}' *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker svarar inte. Starta Docker Desktop, vänta tills det är igång och kör installera.cmd igen." -ForegroundColor Red
    exit 1
}

# 3. Bygg miljön som kontrollerna körs i (görs en gång, tar en stund)
Stoppa-App
& $python $app --bygg
if ($LASTEXITCODE -ne 0) {
    Write-Host "Kunde inte bygga kontrollerna. Läs felet ovanför och fråga läraren." -ForegroundColor Red
    exit 1
}

# 4. Genvägar i Start-menyn och på skrivbordet (utan svart fönster)
$skal = New-Object -ComObject WScript.Shell
foreach ($fil in $genvagar) {
    New-Item -ItemType Directory -Force -Path (Split-Path $fil) | Out-Null
    $genvag = $skal.CreateShortcut($fil)
    $genvag.TargetPath = $pythonw
    $genvag.Arguments = "`"$app`""
    $genvag.WorkingDirectory = $repo
    $genvag.Description = 'Kursappen: din progression i Docker-kursen'
    $genvag.Save()
}

Write-Host ""
Write-Host "Klart! $namn finns nu i Start-menyn och på skrivbordet." -ForegroundColor Green
Write-Host "Startar $namn ..."
Start-Process -FilePath $pythonw -ArgumentList "`"$app`"" -WorkingDirectory $repo
