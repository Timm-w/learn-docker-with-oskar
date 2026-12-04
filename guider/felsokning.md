# Felsökning

Något fungerar inte. Gå igenom stegen **i ordning**. Det mesta hittar du i steg 1–3.

## 1. Lever containern?

```powershell
docker ps -a
docker compose ps -a
```

| STATUS | Betyder |
|---|---|
| `Up 3 minutes` | Kör |
| `Up (healthy)` / `(unhealthy)` | Kör, och healthcheck säger ja / nej |
| `Exited (0)` | Programmet avslutades normalt |
| `Exited (1)` eller annat | Programmet kraschade. Läs loggen |
| `Exited (137)` | Dödades, ofta för att minnet tog slut (OOM) |
| `Restarting` | Kraschar och startas om, om och om igen |

## 2. Vad säger loggen?

```powershell
docker logs NAMN
docker logs -f --tail 20 NAMN          # följ de senaste raderna
docker compose logs chattserver
```

Läs **den sista** raden med ett fel först, och sedan uppåt.

## 3. Är konfigurationen rätt?

```powershell
docker compose config                  # är compose.yaml giltig? (ofta fel indrag)
docker exec NAMN nginx -t              # är nginx-konfigurationen giltig?
docker inspect NAMN                    # allt Docker vet om containern
docker inspect --format "{{.State.OOMKilled}}" NAMN
```

## 4. Gå in i containern

```powershell
docker exec -it NAMN sh                # bash finns inte i alpine-images
```

Inne i containern:

```sh
ls -la /usr/share/nginx/html           # finns filerna?
cat /etc/nginx/conf.d/default.conf     # är det rätt konfiguration?
ps                                     # vilka program kör?
wget -qO- http://localhost/            # svarar programmet inifrån?
getent hosts chattserver               # hittar jag andra containrar?
exit
```

## 5. Når containrarna varandra?

```powershell
docker network ls
docker network inspect NÄT
docker exec NAMN wget -qO- -T 3 http://ANNAN-TJÄNST/
```

## 6. Når du containern utifrån?

```powershell
docker ps                              # står porten i PORTS?
curl.exe -v http://localhost:8080
```

## Vanliga fel

| Fel | Orsak | Lösning |
|---|---|---|
| `Cannot connect to the Docker daemon` | Docker Desktop är inte igång | Starta Docker Desktop |
| `port is already allocated` | Porten används redan | `docker ps`, stoppa den andra eller byt port |
| `Conflict. The container name "/webb" is already in use` | En gammal container har namnet | `docker rm -f webb` |
| `pull access denied` / `manifest unknown` | Fel namn eller tagg på imagen | Kontrollera stavningen |
| `COPY failed: file not found` | Filen finns inte i byggkontexten | Kontrollera mapp och filnamn |
| `failed to read dockerfile` | Filen heter inte exakt `Dockerfile` | Ingen ändelse, stort D |
| `yaml: line 7: did not find expected key` | Fel indrag i compose.yaml | Två mellanslag per nivå, aldrig tabb |
| `host not found in upstream` (nginx) | Namnet i `proxy_pass` finns inte i nätet | Rätt tjänstnamn, samma nätverk, lever tjänsten? |
| `502 Bad Gateway` | nginx nådde inte servern bakom | Lever servern? Rätt port i `proxy_pass`? |
| Ändringen syns inte | Gammal image eller webbläsarens cache | `docker compose up -d --build` och Ctrl+F5 |

## Städa

```powershell
docker rm -f $(docker ps -aq)          # ta bort ALLA containrar (PowerShell och bash)
docker system prune                    # ta bort allt oanvänt (frågar först)
docker system df                       # hur mycket plats tar Docker?
```

➡️ Övning: [07 – Titta in i containern](../07-inuti-containern/)
