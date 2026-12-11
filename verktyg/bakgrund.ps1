# Kursappen Docker på Windows: sköter det som måste göras på datorn. Ingen Python behövs.
#
#   bakgrund.ps1 -Oppna    startar Kursappen (containern kursappen-docker) och öppnar den i webbläsaren
#   bakgrund.ps1 -Loop     körs i bakgrunden (startar med Windows):
#                           - håller containern igång när Docker är igång
#                           - sparar (commit) och pushar elevens arbete med elevens egen git-inloggning
#                           - hämtar lärarens uppdateringar (dina rader vinner vid krock)
#                           - hittar lärarpanelen i klassrummet (för exit tickets)
#   bakgrund.ps1 -Starta   bygger imagen och startar containern på nytt (används av installera.ps1)
#
# Kursappen i containern läser .git/kursappen/autopush.json och larare.txt, som skrivs här.
param([switch]$Oppna, [switch]$Loop, [switch]$Starta)

$ErrorActionPreference = 'Continue'
$repo = Split-Path $PSScriptRoot -Parent
$Container = 'kursappen-docker'
$Image = 'kursappen-docker'
$Port = 5283
$Larare = 'OskarRayFrayssinet'
$LararRepo = "https://github.com/$Larare/learn-docker-with-oskar.git"
$data = Join-Path $repo '.git\kursappen'
New-Item -ItemType Directory -Force -Path $data | Out-Null
$logg = Join-Path $data 'bakgrund.log'

function Logg($text) {
    try { Add-Content -Path $logg -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $text" -Encoding UTF8 } catch { }
}

function Docker-Svarar {
    docker version --format '{{.Server.Version}}' *> $null
    return $LASTEXITCODE -eq 0
}

function Starta-DockerDesktop {
    if (Docker-Svarar) { return $true }
    $exe = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
    if (Test-Path $exe) {
        Start-Process $exe
        for ($i = 0; $i -lt 60; $i++) {
            Start-Sleep -Seconds 3
            if (Docker-Svarar) { return $true }
        }
    }
    return $false
}

function Bygg-Image {
    # Snabbt när inget har ändrats (Docker återanvänder lagren)
    docker build -q -t $Image (Join-Path $repo 'verktyg\kontroll') | Out-Null
    return $LASTEXITCODE -eq 0
}

function Starta-Container([switch]$Nytt) {
    $finns = (docker ps -a --filter "name=^/$Container$" --format '{{.Names}}') -eq $Container
    if ($finns -and -not $Nytt) {
        docker start $Container *> $null
        return $LASTEXITCODE -eq 0
    }
    if ($finns) { docker rm -f $Container *> $null }
    docker run -d --name $Container --restart unless-stopped `
        -p "127.0.0.1:${Port}:${Port}" `
        -v "${repo}:/kurs" -v /var/run/docker.sock:/var/run/docker.sock `
        -e KURSAPPEN_I_DOCKER=1 -e DATA_MAPP=/kurs/.git/kursappen -e PYTHONUNBUFFERED=1 `
        -e "COMPUTERNAME=$env:COMPUTERNAME" -e "USERNAME=$env:USERNAME" `
        --label kursappen.app=1 `
        $Image python /kurs/verktyg/kursappen/app.py --inte-oppna | Out-Null
    return $LASTEXITCODE -eq 0
}

function Vanta-PaAppen {
    for ($i = 0; $i -lt 40; $i++) {
        try {
            Invoke-WebRequest -Uri "http://127.0.0.1:$Port/api/status" -UseBasicParsing -TimeoutSec 2 | Out-Null
            return $true
        } catch { Start-Sleep -Milliseconds 500 }
    }
    return $false
}

# ------------------------------------------------------------------ lärarpanelen
function Hitta-Lararpanelen {
    $udp = New-Object System.Net.Sockets.UdpClient
    try {
        $udp.EnableBroadcast = $true
        $udp.Client.ReceiveTimeout = 2000
        $fraga = [Text.Encoding]::ASCII.GetBytes('LARARPANEL?')
        [void]$udp.Send($fraga, $fraga.Length, (New-Object Net.IPEndPoint([Net.IPAddress]::Broadcast, 5282)))
        [void]$udp.Send($fraga, $fraga.Length, (New-Object Net.IPEndPoint([Net.IPAddress]::Loopback, 5282)))
        $fran = New-Object Net.IPEndPoint([Net.IPAddress]::Any, 0)
        $svar = [Text.Encoding]::ASCII.GetString($udp.Receive([ref]$fran))
        if ($svar.StartsWith('LARARPANEL ')) {
            $ip = $fran.Address.ToString()
            # Lärarpanelen på samma dator: containern når den via host.docker.internal
            if ($ip -eq '127.0.0.1') { $ip = 'host.docker.internal' }
            return "http://${ip}:$($svar.Split(' ')[1].Trim())"
        }
    } catch { } finally { $udp.Close() }
    return $null
}

# ------------------------------------------------------------------ autopush
$script:senastForsok = [DateTime]::MinValue
$script:senastHamtat = [DateTime]::MinValue
$script:senastPushat = $null
$Lugn = 90        # sekunder utan ändringar innan commit
$Intervall = 240  # högst så här ofta

# Inte "Git": PowerShell skiljer inte på stora och små bokstäver, och funktionen skulle anropa sig själv
function KorGit { & git.exe -C $repo @args 2>&1 | ForEach-Object { "$_" } }

function Skriv-Lage($lage, $meddelande) {
    $json = @{ lage = $lage; meddelande = $meddelande; senast = $script:senastPushat } | ConvertTo-Json -Compress
    try { [IO.File]::WriteAllText((Join-Path $data 'autopush.json'), $json) } catch { }
}

function Autopush {
    $env:GIT_TERMINAL_PROMPT = '0'
    $env:GCM_INTERACTIVE = 'never'
    $origin = (KorGit remote get-url origin) -join ''
    if ($LASTEXITCODE -ne 0 -or -not $origin) { return Skriv-Lage 'fel' 'Repot saknar origin. Har du klonat din fork?' }
    if ($origin -match "github\.com[/:]$Larare/") { return Skriv-Lage 'fel' 'origin pekar på lärarens repo, inte din fork.' }
    $gitmapp = Join-Path $repo '.git'
    foreach ($f in 'MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply') {
        if (Test-Path (Join-Path $gitmapp $f)) { return Skriv-Lage 'vantar' 'Väntar: en merge pågår. Dubbelklicka på uppdatera.cmd.' }
    }
    $gren = (KorGit symbolic-ref --short -q HEAD) -join ''
    if (-not $gren) { return Skriv-Lage 'vantar' 'Väntar: du står inte på en gren.' }
    if (-not ((KorGit config user.email) -join '')) {
        $agare = if ($origin -match 'github\.com[/:]([^/]+)/') { $Matches[1] } else { $env:USERNAME }
        KorGit config user.name $agare | Out-Null
        KorGit config user.email "$agare@users.noreply.github.com" | Out-Null
    }

    $andrade = @(KorGit status --porcelain | Where-Object { $_.Length -gt 3 -and $_[2] -eq ' ' })
    $nu = Get-Date
    # Senast ändrade filen: vänta tills eleven har varit stilla en stund
    $senast = [DateTime]::MinValue
    foreach ($rad in $andrade) {
        $fil = Join-Path $repo (($rad.Substring(3) -split ' -> ')[-1].Trim('"'))
        if (Test-Path $fil -PathType Leaf) {
            $t = (Get-Item $fil).LastWriteTime
            if ($t -gt $senast) { $senast = $t }
        }
    }
    $nyttFranLararen = $false
    if (($nu - $script:senastHamtat).TotalSeconds -gt $Intervall) {
        $script:senastHamtat = $nu
        if (-not ((KorGit remote get-url upstream) -join '')) { KorGit remote add upstream $LararRepo | Out-Null }
        KorGit fetch -q upstream | Out-Null
        if ($LASTEXITCODE -eq 0) {
            $n = (KorGit rev-list --count "HEAD..upstream/$gren") -join ''
            $nyttFranLararen = $LASTEXITCODE -eq 0 -and $n -match '^\d+$' -and [int]$n -gt 0
        }
    }
    $opushade = 1
    $text = (KorGit rev-list --count "origin/$gren..HEAD") -join ''
    if ($LASTEXITCODE -eq 0 -and $text -match '^\d+$') { $opushade = [int]$text }
    if ($andrade.Count -eq 0 -and $opushade -eq 0 -and -not $nyttFranLararen) {
        return Skriv-Lage 'ok' $(if ($script:senastPushat) { "Pushat $($script:senastPushat). Allt är pushat." } else { 'Allt är pushat.' })
    }
    if ($andrade.Count -gt 0 -and (($nu - $senast).TotalSeconds -lt $Lugn -or ($nu - $script:senastForsok).TotalSeconds -lt $Intervall)) {
        return Skriv-Lage 'vantar' 'Sparas och pushas av sig själv om en liten stund.'
    }
    $script:senastForsok = $nu

    if ($andrade.Count -gt 0) {
        KorGit add -A | Out-Null
        $ut = (KorGit commit -q -m "Autosparat av Kursappen $($nu.ToString('yyyy-MM-dd HH:mm'))") -join ' '
        if ($LASTEXITCODE -ne 0 -and $ut -notmatch 'nothing to commit') { return Skriv-Lage 'fel' "Kunde inte committa: $ut" }
    }
    if ($nyttFranLararen) {
        $ut = (KorGit merge -q --no-edit -X ours -m 'Uppdatering från läraren' "upstream/$gren") -join ' '
        if ($LASTEXITCODE -ne 0) {
            foreach ($fil in (KorGit diff --name-only --diff-filter=U)) {
                KorGit checkout --ours -- $fil | Out-Null
                if ($LASTEXITCODE -eq 0 -and (Test-Path (Join-Path $repo $fil))) { KorGit add -- $fil | Out-Null }
                else { KorGit checkout --theirs -- $fil | Out-Null; KorGit add -A -- $fil | Out-Null }
            }
            KorGit commit -q --no-edit | Out-Null
            if ($LASTEXITCODE -ne 0) { KorGit merge --abort | Out-Null; return Skriv-Lage 'fel' 'Lärarens uppdatering gick inte att slå ihop. Dubbelklicka på uppdatera.cmd.' }
        }
        Logg 'Hämtade lärarens uppdatering'
    }
    $ut = (KorGit push -q origin "HEAD:$gren") -join ' '
    if ($LASTEXITCODE -ne 0 -and $ut -match 'rejected|fetch first|non-fast-forward') {
        KorGit pull -q --no-rebase --no-edit -X ours origin $gren | Out-Null
        $ut = (KorGit push -q origin "HEAD:$gren") -join ' '
    }
    if ($LASTEXITCODE -ne 0) {
        Logg "push: $ut"
        if ($ut -match 'Authentication|could not read Username|terminal prompts disabled|403') {
            return Skriv-Lage 'fel' 'Kursappen får inte pusha åt dig än. Kör git push en gång i terminalen och logga in.'
        }
        return Skriv-Lage 'fel' "Push misslyckades: $ut"
    }
    $script:senastPushat = $nu.ToString('HH:mm')
    Skriv-Lage 'ok' "Pushat $($script:senastPushat). Läraren ser din progression om några minuter."
}

# ------------------------------------------------------------------ start

if ($Starta) {
    if (-not (Starta-DockerDesktop)) { Write-Host 'Docker svarar inte. Starta Docker Desktop och försök igen.' -ForegroundColor Red; exit 1 }
    Write-Host 'Bygger Kursappens container (första gången tar det en stund) ...'
    if (-not (Bygg-Image)) { Write-Host 'Kunde inte bygga containern. Läs felet ovanför.' -ForegroundColor Red; exit 1 }
    if (-not (Starta-Container -Nytt)) { Write-Host 'Kunde inte starta Kursappen. Används port 5283 av något annat?' -ForegroundColor Red; exit 1 }
    if (-not (Vanta-PaAppen)) { Write-Host 'Kursappen startade inte. Kör: docker logs kursappen-docker' -ForegroundColor Red; exit 1 }
    exit 0
}

# Bakgrunden ska bara köras en gång per repo
$mutex = New-Object Threading.Mutex($false, 'Local\KursappenDockerBakgrund')
$arEnsam = $false
try { $arEnsam = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $arEnsam = $true }

if ($Oppna) {
    if (-not $arEnsam) {
        # bakgrunden körs redan någon annanstans: starta bara containern och öppna
    } else {
        $mutex.ReleaseMutex()
        Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-Loop'
    }
    if (Starta-DockerDesktop) {
        if (-not (Starta-Container)) { Bygg-Image | Out-Null; Starta-Container -Nytt | Out-Null }
        Vanta-PaAppen | Out-Null
    }
    Start-Process "http://localhost:$Port/"
    exit 0
}

if ($Loop) {
    if (-not $arEnsam) { exit 0 }
    Logg 'Bakgrunden startade'
    Starta-DockerDesktop | Out-Null
    $senastLarare = [DateTime]::MinValue
    while ($true) {
        try {
            if (Docker-Svarar) {
                $igang = (docker ps --filter "name=^/$Container$" --format '{{.Names}}') -eq $Container
                if (-not $igang) {
                    if (-not (Starta-Container)) { Bygg-Image | Out-Null; Starta-Container -Nytt | Out-Null }
                }
            }
            if (((Get-Date) - $senastLarare).TotalSeconds -gt 60) {
                $senastLarare = Get-Date
                $adress = Hitta-Lararpanelen
                $fil = Join-Path $data 'larare.txt'
                if ($adress) { [IO.File]::WriteAllText($fil, $adress) }
            }
            Autopush
        } catch {
            Logg "fel: $($_.Exception.Message)"
        }
        Start-Sleep -Seconds 30
    }
}
