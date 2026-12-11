# Kommandon

Alla kommandon i kursen på ett ställe. Kör dem i PowerShell. Skriv alltid `curl.exe`, inte `curl`.

## Grunderna

```
docker --version

docker images

docker ps

docker ps -a

docker run --name namnpåcontainer -p portnummerpådatorn:portnummerpåcontainer imagenamnet

docker stop namnpåcontainer

docker rm namnpåcontainer
```

## Containrar

| Kommando | Gör |
|---|---|
| `docker run -d --name webb -p 8080:80 nginx:alpine` | Starta en container i bakgrunden |
| `docker run -it --rm alpine sh` | Ett skal i en ny container, som tas bort efteråt |
| `docker ps` / `docker ps -a` | Körande / alla containrar |
| `docker stop webb` / `docker start webb` | Stoppa / starta |
| `docker rm -f webb` | Stoppa och ta bort |
| `docker logs webb` / `docker logs -f webb` | Visa / följ loggen |
| `docker exec -it webb sh` | Ett skal i en körande container |
| `docker cp webb:/sökväg/fil .` | Kopiera en fil ut ur en container |
| `docker inspect webb` | Allt Docker vet om containern |
| `docker stats --no-stream` | CPU och minne per container |

## Images

| Kommando | Gör |
|---|---|
| `docker images` | Images på datorn |
| `docker pull nginx:alpine` | Hämta en image |
| `docker build -t namn:1.0 .` | Bygg en image från Dockerfile i den här mappen |
| `docker history namn:1.0` | Lagren i en image |
| `docker rmi namn:1.0` | Ta bort en image |

## Nätverk och volymer

| Kommando | Gör |
|---|---|
| `docker network ls` | Alla nätverk |
| `docker network create --subnet 10.10.1.0/24 mittnat` | Skapa ett nätverk med eget subnät |
| `docker network inspect mittnat` | Subnät, gateway och containrar i nätet |
| `docker volume ls` | Alla volymer |
| `docker volume inspect namn` | Var volymen ligger |
| `docker volume rm namn` | Ta bort en volym |

## Docker Compose (i mappen med compose.yaml)

| Kommando | Gör |
|---|---|
| `docker compose up -d` | Starta allt |
| `docker compose up -d --build` | Bygg om och starta |
| `docker compose ps` / `ps -a` | Status |
| `docker compose logs -f tjänst` | Följ loggen för en tjänst |
| `docker compose exec tjänst sh` | Skal i en tjänst |
| `docker compose restart tjänst` | Starta om en tjänst |
| `docker compose down` / `down -v` | Ta bort allt / även volymerna |
| `docker compose config` | Kontrollera compose.yaml |
| `docker compose run --rm -e KLIENTER=100 belastning` | Kör belastningstestet (övning 16) |

## Nätverk på din dator

| Kommando | Gör |
|---|---|
| `ipconfig` | Din IP-adress, nätmask och gateway |
| `nslookup example.com` | Fråga DNS efter en adress |
| `curl.exe -v http://localhost:8080` | Hela HTTP-förfrågan och svaret |
| `curl.exe -I http://localhost:8080` | Bara headers |
| `Get-NetTCPConnection -State Listen` | Portar som lyssnar |

## nginx

| Kommando | Gör |
|---|---|
| `docker exec webb nginx -t` | Kontrollera konfigurationen |
| `docker exec webb nginx -s reload` | Läs in konfigurationen igen |

## Kursappen och git

| Kommando | Gör |
|---|---|
| Ikonen **Kursappen Docker** | Starta Kursappen (http://localhost:5283) |
| `.\testa.cmd 05` | Testa övning 05 med samma kontroller som autorättningen (`.\testa.cmd` = alla) |
| `.\installera.cmd` | Installera Kursappen: ikon i Start-menyn och på skrivbordet |
| `.\dashboard.cmd` | Starta Kursappen utan att installera, med ett fönster som visar vad den gör |
| `.\avinstallera.cmd` | Ta bort Kursappen (din kod påverkas inte) |
| `git status` | Vad har ändrats? |
| `git add .` → `git commit -m "..."` → `git push` | Spara och skicka in |
| `.\uppdatera.cmd` | Hämta nytt från läraren, dina svar vinner vid krock |
| `git pull --no-rebase --no-edit -X ours upstream main` | Samma sak för hand |
| `git merge --abort` | Avbryt en merge som har fastnat i `CONFLICT` |

## Python

| Kommando | Gör |
|---|---|
| `python --version` (eller `py --version`) | Vilken Python som finns |
| `python prova.py` | Kör ett program |
| `python` | Interaktivt läge: prova kod direkt (`exit()` avslutar) |
| `pip install websockets` | Installera ett bibliotek |
| `python -c "import natverk; print(natverk.binart(5))"` | Kör en rad kod |

## Städa

| Kommando | Gör |
|---|---|
| `docker rm -f $(docker ps -aq)` | Ta bort alla containrar |
| `docker system prune` | Ta bort allt oanvänt (frågar först) |
| `docker system df` | Hur mycket plats Docker använder |
