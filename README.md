# Lär dig Docker med Oskar 🐳

Övningar i Docker, nätverk och övervakning som rättas automatiskt. Du kör containrar, skriver filer och svar,
och **Kursappen** visar direkt vad som är klart. När du pushar till GitHub rättas allt igen, och läraren ser hur långt du har kommit.

**Du lär dig:** IP-adresser och subnät, portar och protokoll, images och containrar, Dockerfile, volymer, Docker-nätverk,
nginx som webbserver och reverse proxy, Docker Compose, felsökning, Prometheus, Grafana, och att övervaka en riktig app
under belastning: ett chattrum som du bygger ut med egna emojis, chattrum och animationer. Till sist programmerar du
nätverk och automatisering i Python, och bygger en chattbot.

## 🚀 Kom igång – steg för steg

Gör stegen **i ordning**, en gång. Det tar ungefär 20 minuter. Fastnar du, se [Om något strular](#om-något-strular).

### Steg 0: Det här behöver du

| Program | Hämta här | Kontrollera i PowerShell |
|---|---|---|
| Ett **GitHub-konto** | github.com → *Sign up* | – |
| **Git** | git-scm.com/downloads (eller `winget install Git.Git`) | `git --version` |
| **Docker Desktop** | docker.com/products/docker-desktop | `docker version` ska visa både *Client* och *Server* |
| **Python 3.10 eller senare** (för Kursappen) | `winget install Python.Python.3.13`, eller python.org (kryssa i *Add python.exe to PATH*) | `py --version` eller `python --version` |
| **VS Code** | code.visualstudio.com | – |

Öppna **PowerShell**: tryck på Windows-tangenten, skriv `powershell` och tryck Enter.

> **Docker Desktop måste vara igång** när du arbetar. Valen i aktivitetsfältet ska vara stilla (inte animerad).

### Steg 1: Forka repot

Klicka på **Fork** uppe till höger på den här sidan och sedan på **Create fork**.
Kontrollera att det står **ditt-namn / learn-docker-with-oskar** överst.

### Steg 2: Slå på autorättningen

I **din fork**: gå till fliken **Actions** och klicka på den gröna knappen
**I understand my workflows, go ahead and enable them**.
*(Hoppar du över det här rättas ingenting när du pushar.)*

### Steg 3: Klona din fork till datorn

> ⚠ **Klona din fork, inte lärarens repo.** Adressen ska innehålla **ditt** GitHub-namn, inte `OskarRayFrayssinet`.

Byt `DITT-NAMN` mot **ditt eget** GitHub-namn:

```powershell
mkdir C:\github-repos
cd C:\github-repos
git clone https://github.com/DITT-NAMN/learn-docker-with-oskar.git
cd learn-docker-with-oskar
```

### Steg 4: Koppla till lärarens repo

Då kan du hämta nya övningar när läraren lägger ut dem:

```powershell
git remote add upstream https://github.com/OskarRayFrayssinet/learn-docker-with-oskar.git
git remote -v
```

`origin` ska ha **ditt** namn och `upstream` lärarens.

### Steg 5: Tala om vem du är för git

Använd samma e-post som på GitHub:

```powershell
git config --global user.name "Förnamn Efternamn"
git config --global user.email "din-epost@exempel.se"
```

### Steg 6: Installera Kursappen

Dubbelklicka på **`installera.cmd`** i repomappen (eller skriv `.\installera.cmd` i PowerShell).
Första gången tar det någon minut. Då får du programmet **Kursappen Docker** i Start-menyn och på skrivbordet,
och den öppnas på **http://localhost:5283**.

Kursappen kontrollerar dina övningar **varje gång du sparar**, hittar lärarpanelen i klassrummet av sig själv
och tar emot lärarens exit tickets. Låt den vara igång under lektionen. Klicka på **⚙ Inställningar** och skriv ditt namn.

### Steg 7: Sätt igång

```powershell
code .
```

1. Läs **[Så jobbar du i kursen](guider/sa-jobbar-du.md)**.
2. Öppna **[övning 01](01-hej-docker/)** och börja.

✅ **Du är klar med uppstarten när** Kursappen visar ditt namn och listan med övningar.

### Om något strular

| Problem | Lösning |
|---|---|
| `git` eller `docker` känns inte igen | Installera programmet (steg 0) och **starta om PowerShell** |
| `docker version` visar bara *Client* | Docker Desktop är inte igång. Starta det och vänta |
| Docker Desktop vill ha WSL | Följ instruktionen i Docker Desktop, eller kör `wsl --install` som administratör och starta om datorn |
| `git push` ger `403`, eller Kursappen visar en röd ruta om lärarens repo | Du har klonat lärarens repo i stället för din fork. Ditt arbete finns kvar. Koppla om (byt `DITT-NAMN`):<br>`git remote set-url origin https://github.com/DITT-NAMN/learn-docker-with-oskar.git`<br>`git remote add upstream https://github.com/OskarRayFrayssinet/learn-docker-with-oskar.git`<br>`git push -u origin main` |
| `git push` nämner `workflow` och `scope` | Logga in igen: `cmdkey /delete:git:https://github.com` och sedan `git push`. Välj inloggning i webbläsaren |
| `installera.cmd` hittar inte Python | Installera Python (steg 0), **starta om PowerShell** och kör `installera.cmd` igen |
| Kursappen öppnas inte | Starta den med `.\dashboard.cmd`. Då syns ett fönster med felet |
| Kursappen säger *Docker svarar inte* | Starta Docker Desktop. Kursappen fortsätter av sig själv |
| Kursappen hittar inte lärarpanelen | Klicka på **⚙ Inställningar** och skriv in adressen som läraren visar |
| `port is already allocated` | En annan container använder porten: `docker ps`, sedan `docker rm -f NAMN` |
| Annat | [Felsökning](guider/felsokning.md), fråga en kompis, räck upp handen |

---

## Varje lektion

```
 Starta Docker   Hämta nytt  →  Läs guide  →  Gör uppgifter  →  Kursappen  →  Commit  →  Push
 Desktop         från läraren   och README    (filer, svar)     visar live    (spara)    (rättning)
```

```powershell
cd C:\github-repos\learn-docker-with-oskar
git pull --no-rebase --no-edit upstream main    # 1. hämta nytt från läraren
code .                                          # 2. öppna i VS Code
# ... jobba, Kursappen (http://localhost:5283) visar dina resultat när du sparar ...
git add .                                       # 3. välj alla ändringar
git commit -m "Gjort övning 05"                 # 4. spara en version
git push                                        # 5. skicka in, rättningen startar
```

Rättningen på GitHub syns under fliken **Actions** i din fork. Klicka på den senaste körningen för en tabell med alla uppgifter.

---

## Övningar

| Nr | Övning | Läs först |
|---|---|---|
| | **Nätverk och grunder** | |
| 01 | [Hej Docker](01-hej-docker/) | [Vad är Docker?](guider/vad-ar-docker.md) |
| 02 | [Din första nginx-container](02-nginx-container/) | [Docker-nätverk](guider/docker-natverk.md) |
| 03 | [IP-adresser och subnät](03-ip-och-subnat/) | [IP-adresser och subnät](guider/ip-adresser-och-subnat.md) |
| 04 | [Portar och protokoll](04-portar-och-protokoll/) | [Portar och protokoll](guider/portar-och-protokoll.md) |
| | **Docker** | |
| 05 | [Egen hemsida med volym](05-egen-hemsida-volym/) | [Volymer](guider/volymer.md) |
| 06 | [Bygg en egen image](06-dockerfile/) | [Dockerfile](guider/dockerfile.md) |
| 07 | [Titta in i containern](07-inuti-containern/) | [Felsökning](guider/felsokning.md) |
| 08 | [nginx-konfiguration](08-nginx-config/) | [nginx](guider/nginx.md) |
| 09 | [Docker-nätverk](09-docker-natverk/) | [Docker-nätverk](guider/docker-natverk.md) |
| 10 | [Docker Compose](10-docker-compose/) | [Docker Compose](guider/docker-compose.md) |
| | **Chatten** | |
| 11 | [Chatten: chattövningarna 1–19](11-chatten/) | [chatt/README.md](chatt/README.md) |
| 12 | [Egna emojis i chatten](12-egna-emojis/) | [Volymer](guider/volymer.md) |
| 13 | [Anpassa chatten: animationer, rum, spara och återuppta](13-anpassa-chatten/) | [Volymer](guider/volymer.md) |
| | **Övervakning** | |
| 14 | [Prometheus](14-prometheus/) | [Övervakning](guider/overvakning.md), [Prometheus](guider/prometheus.md) |
| 15 | [Grafana](15-grafana/) | [Grafana](guider/grafana.md) |
| 16 | [Övervaka chatten: belastningstester och slutsatser](16-overvaka-chatten/) | Alla tre ovan |
| | **Python** | |
| 17 | [Python och nätverk: subnät, socket, en egen server](17-python-natverk/) | [Python för nätverk](guider/python-natverk.md) |
| 18 | [Automatisering med Python](18-python-automatisering/) | [Automatisering med Python](guider/python-automatisering.md) |
| 19 | [Chattbot i Python](19-chattbot/) | [Automatisering med Python](guider/python-automatisering.md) |

Alla guider: **[guider/](guider/README.md)** · Alla kommandon: **[COMMANDS.md](COMMANDS.md)**

## Chatten

I mappen [`chatt`](chatt/) finns ett chattrum med en Node-server och nginx-klienter som pratar via WebSocket.
Du startar det, förstår det, felsöker det och bygger ut det i övning 11–13, övervakar det i övning 16 och bygger en bot till det i övning 19.

```powershell
cd chatt
docker compose up -d --build
```

Öppna http://localhost:8081 och http://localhost:8082 i två flikar.

---

## Nya övningar från läraren

Läraren lägger till nya övningar och rättelser i sitt repo. De kommer **inte** automatiskt till din fork.

**Kolla om det finns något nytt:** öppna din fork på GitHub. Står det *This branch is 3 commits behind* finns det uppdateringar.
Eller i PowerShell:

```powershell
git fetch upstream
git log --oneline HEAD..upstream/main
```

**Hämta:** committa ditt eget arbete först.

```powershell
git add .
git commit -m "Mitt arbete"
git pull --no-rebase --no-edit upstream main
git push
```

Kursappen startar om av sig själv om läraren har uppdaterat den. Står det `CONFLICT`: räck upp handen.
