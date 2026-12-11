# =========================================================================
#  Installerar Kursappen (Docker-kursen) som ett vanligt program med ikon
#  i Start-menyn och på skrivbordet.
#
#  Du behöver inte köra den här filen direkt. Dubbelklicka i stället på:
#    installera.cmd      installerar Kursappen (eller installerar om)
#    avinstallera.cmd    tar bort Kursappen
#
#  Kursappen körs i en container (kursappen-docker) med repomappen inkopplad,
#  så det enda som behövs är Docker Desktop och git. Ingen Python på datorn.
#  När läraren uppdaterar appen startar den om av sig själv.
#  verktyg\bakgrund.ps1 startar med Windows: håller containern igång, pushar
#  ditt arbete. Kursappen är bara din egen: den skickar inget till läraren.
# =========================================================================
param([switch]$Avinstallera, [switch]$BaraInstallera)

# Continue: felen från docker kontrolleras med $LASTEXITCODE i stället
$ErrorActionPreference = 'Continue'
$repo = Split-Path $PSScriptRoot -Parent
$bakgrund = Join-Path $PSScriptRoot 'bakgrund.ps1'
$namn = 'Kursappen Docker'
$genvagar = @(
    (Join-Path ([Environment]::GetFolderPath('Programs')) "$namn.lnk"),
    (Join-Path ([Environment]::GetFolderPath('Desktop')) "$namn.lnk")
)
$autostart = Join-Path ([Environment]::GetFolderPath('Startup')) "$namn.lnk"
$powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'

function Stoppa-Allt {
    # Äldre Kursapp (Python på datorn) som håller port 5283
    try { Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:5283/api/stang' -TimeoutSec 3 | Out-Null; Start-Sleep -Seconds 1 } catch { }
    Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^pythonw?\.exe$|^py\.exe$' -and $_.CommandLine -like '*kursappen*app.py*' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    # Bakgrunden
    Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like '*bakgrund.ps1*-Loop*' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    docker rm -f kursappen-docker *> $null
}

Write-Host ""
if ($Avinstallera) {
    Stoppa-Allt
    ($genvagar + $autostart) | Where-Object { Test-Path $_ } | Remove-Item
    # Rester från äldre versioner med Python på datorn
    $pyMapp = Join-Path $env:LOCALAPPDATA 'KursappenDocker\python'
    $anvandarPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    if ($anvandarPath) {
        [Environment]::SetEnvironmentVariable('Path', (($anvandarPath -split ';') | Where-Object { $_ -and $_ -ne $pyMapp }) -join ';', 'User')
    }
    if (Test-Path $pyMapp) { Remove-Item $pyMapp -Recurse -Force }
    Write-Host "$namn är avinstallerad. Dina filer och commits påverkas inte." -ForegroundColor Green
    exit 0
}

# 0. Först: spara ditt arbete, hämta lärarens senaste version och se till att lärarens filer är hela.
#    uppdatera.ps1 gör det och startar sedan den här filen igen med -BaraInstallera.
if (-not $BaraInstallera -and (Test-Path (Join-Path $repo '.git'))) {
    & $powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'uppdatera.ps1') -Installera
    exit $LASTEXITCODE
}

# 1. Git och Docker
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Git är inte installerat. Räck upp handen." -ForegroundColor Red
    exit 1
}
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "Docker Desktop är inte installerat. Räck upp handen." -ForegroundColor Red
    exit 1
}

# 2. Stäng det som är igång och starta Kursappen i en container
Stoppa-Allt
Write-Host "Startar Docker och bygger Kursappen (första gången tar det någon minut) ..."
& $powershell -NoProfile -ExecutionPolicy Bypass -File $bakgrund -Starta
if ($LASTEXITCODE -ne 0) {
    Write-Host "Kursappen kunde inte starta. Räck upp handen och visa den här rutan." -ForegroundColor Red
    exit 1
}

# 3. Genvägar: Start-menyn och skrivbordet öppnar Kursappen, och bakgrunden startar med Windows (utan fönster)
$skal = New-Object -ComObject WScript.Shell
foreach ($fil in $genvagar) {
    New-Item -ItemType Directory -Force -Path (Split-Path $fil) | Out-Null
    $genvag = $skal.CreateShortcut($fil)
    $genvag.TargetPath = $powershell
    $genvag.Arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$bakgrund`" -Oppna"
    $genvag.WorkingDirectory = $repo
    $genvag.WindowStyle = 7
    $genvag.Description = 'Kursappen: din progression i Docker-kursen'
    $genvag.Save()
}
$genvag = $skal.CreateShortcut($autostart)
$genvag.TargetPath = $powershell
$genvag.Arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$bakgrund`" -Loop"
$genvag.WorkingDirectory = $repo
$genvag.WindowStyle = 7
$genvag.Description = 'Kursappen: pushar ditt arbete av sig själv och håller appen igång'
$genvag.Save()

Write-Host ""
Write-Host "Klart! $namn finns nu i Start-menyn och på skrivbordet, och startar med Windows." -ForegroundColor Green
Write-Host "Den sparar och pushar ditt arbete av sig själv, så att läraren ser din progression."
& $powershell -NoProfile -ExecutionPolicy Bypass -File $bakgrund -Oppna
