# Hämtar lärarens uppdateringar till din fork utan merge-konflikter.
# Ditt eget arbete vinner alltid: där både du och läraren har ändrat samma rader behålls dina rader.
# Körs via uppdatera.cmd i repomappen.

$ErrorActionPreference = 'Continue'
$Larare = 'https://github.com/OskarRayFrayssinet/learn-docker-with-oskar.git'
Set-Location (Split-Path $PSScriptRoot -Parent)

function Steg($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }
function Fel($text)  { Write-Host ""; Write-Host "FEL: $text" -ForegroundColor Red; Write-Host "Räck upp handen och visa den här rutan."; exit 1 }

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Fel "Git är inte installerat." }
git rev-parse --git-dir *> $null
if ($LASTEXITCODE -ne 0) { Fel "Den här mappen är inget git-repo. Klona din fork först (README, steg 3)." }

# Vet git inte vem du är? Använd ditt GitHub-namn från origin (bara i det här repot).
if (-not (git config user.email)) {
    $agare = if ((git remote get-url origin 2>$null) -match 'github\.com[/:]([^/]+)/') { $Matches[1] } else { $env:USERNAME }
    git config user.name $agare
    git config user.email "$agare@users.noreply.github.com"
}

# origin ska vara elevens fork, upstream lärarens repo
$origin = git remote get-url origin 2>$null
if ($origin -match 'OskarRayFrayssinet/learn-docker-with-oskar') {
    Fel "origin pekar på lärarens repo, inte din fork. Se 'Om något strular' i README."
}
$upstream = git remote get-url upstream 2>$null
if (-not $upstream) {
    Steg "Kopplar till lärarens repo (upstream)"
    git remote add upstream $Larare
} elseif ($upstream -notmatch 'OskarRayFrayssinet/learn-docker-with-oskar') {
    git remote set-url upstream $Larare
}

# En halvfärdig merge från tidigare (CONFLICT) avbryts. Dina committade filer finns kvar.
if (Test-Path (Join-Path (git rev-parse --git-dir) 'MERGE_HEAD')) {
    Steg "Avbryter en tidigare merge som fastnade"
    git merge --abort
}

Steg "Sparar ditt arbete (commit)"
git add -A
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git commit -q -m "Mitt arbete innan uppdatering från läraren"
    if ($LASTEXITCODE -ne 0) { Fel "Kunde inte committa ditt arbete." }
    Write-Host "Sparat."
} else {
    Write-Host "Inget nytt att spara."
}

$fore = git rev-parse HEAD
Steg "Hämtar från läraren"
git fetch upstream
if ($LASTEXITCODE -ne 0) { Fel "Kunde inte nå lärarens repo. Är du ansluten till internet?" }

$nya = git rev-list --count HEAD..upstream/main
if ([int]$nya -eq 0) {
    Write-Host "Du har redan allt nytt från läraren."
} else {
    Write-Host "$nya nya commits från läraren."
    Steg "Slår ihop (ditt arbete vinner vid krock)"
    git merge upstream/main --no-edit -X ours -m "Uppdatering från läraren"
    if ($LASTEXITCODE -ne 0) {
        # Kvarvarande krockar (t.ex. en fil som den ena har tagit bort): behåll din version om den finns.
        foreach ($fil in (git diff --name-only --diff-filter=U)) {
            git checkout --ours -- "$fil" 2>$null
            if ($LASTEXITCODE -eq 0 -and (Test-Path $fil)) { git add -- "$fil" }
            else { git checkout --theirs -- "$fil" 2>$null; git add -A -- "$fil" }
        }
        git commit -q --no-edit
        if ($LASTEXITCODE -ne 0) { git merge --abort; Fel "Uppdateringen gick inte att slå ihop. Inget är ändrat." }
    }
    Write-Host "Klart."
}

Steg "Skickar till din fork (push)"
git push -q origin HEAD
if ($LASTEXITCODE -ne 0) {
    git pull -q --no-rebase --no-edit -X ours origin HEAD
    git push -q origin HEAD
    if ($LASTEXITCODE -ne 0) { Fel "Push misslyckades. Ditt arbete är sparat lokalt." }
}

Write-Host ""
Write-Host "Uppdaterat!" -ForegroundColor Green

# Installera Kursappen (och Python) om den inte är installerad, eller om läraren har ändrat installationen.
$valFil = Join-Path $env:LOCALAPPDATA 'KursappenDocker\python.txt'
$sokvag = if (Test-Path $valFil) { ((Get-Content $valFil -Raw) + '').Trim() } else { '' }
$pythonOk = $sokvag -and (Test-Path $sokvag)
$installerAndrad = git diff --name-only $fore HEAD -- verktyg/installera.ps1 verktyg/kontroll/Dockerfile
if (-not $pythonOk -or $installerAndrad) {
    Steg "Installerar Kursappen"
    powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'installera.ps1')
} else {
    Write-Host "Kursappen startar om av sig själv om den har ändrats."
}
