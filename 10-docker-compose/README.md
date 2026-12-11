# Övning 10: Docker Compose

**Läs först:** [Guide: Docker Compose](../guider/docker-compose.md)

Hittills har du skrivit långa `docker run`-kommandon. Med **Docker Compose** beskriver du allt i en fil,
`compose.yaml`, och startar hela systemet med ett kommando.

## Det här bygger du

```
                  ┌──────────────────── Compose-nätverk ────────────────────┐
Webbläsare        │                                                         │
localhost:9000 ──►│  web (nginx)  ── /      → statiska filer i ./html       │
                  │               ── /api/  → api:80  (whoami)              │
                  └─────────────────────────────────────────────────────────┘
```

- `web`: nginx som visar en webbsida **och** fungerar som *reverse proxy*
- `api`: en liten testtjänst ([traefik/whoami](https://hub.docker.com/r/traefik/whoami)) som svarar med information om sig själv

Containrarna hittar varandra **via tjänstens namn**. nginx skickar vidare till `http://api:80`.

Starta och stoppa (i den här mappen):

```powershell
docker compose up -d
docker compose ps
docker compose logs web
docker compose down
```

Har du skrivit fel i `compose.yaml`? `docker compose config` visar felet.

---

## Uppgift 1: Tjänsten api

Lägg till tjänsten `api` i `compose.yaml` med `image: traefik/whoami`. Indrag görs med **två mellanslag**, aldrig tabb.

## Uppgift 2: Port 9000

Ändra så att webbplatsen nås på **http://localhost:9000**. Kör `docker compose up -d` igen.
Compose ser ändringen och återskapar bara `web`.

## Uppgift 3: Startordning

`web` ska starta efter `api`:

```yaml
    depends_on:
      - api
```

## Uppgift 4: Reverse proxy

Skriv i `nginx/default.conf` så att allt under `/api/` skickas vidare till `api`:

```nginx
location /api/ {
    proxy_pass http://api:80/;
}
```

Starta om: `docker compose restart web`. Öppna **http://localhost:9000/api/**. Du ska se en text som börjar med `Hostname:`.

## Uppgift 5: Healthcheck

Docker kan själv fråga en tjänst om den mår bra. Lägg till `/health` i `nginx/default.conf` (som i övning 08)
och en healthcheck för `web` i `compose.yaml`:

```yaml
    healthcheck:
      test: ["CMD", "wget", "-qO-", "http://localhost/health"]
      interval: 10s
      timeout: 3s
      retries: 3
```

Efter en stund visar `docker compose ps` statusen `(healthy)`.

---

### Bonus: skala upp

```powershell
docker compose up -d --scale api=3
docker compose restart web
```

Ladda om **http://localhost:9000/api/** flera gånger och titta på raden `Hostname:`. nginx fördelar anropen mellan tre containrar.

✅ **Klar när** Kursappen visar 5/5 för övning 10. Testa själv innan du pushar: `.\testa.cmd 10` Stäng ner: `docker compose down`

➡️ Nästa: [Övning 11: Chatten](../11-chatten/)
