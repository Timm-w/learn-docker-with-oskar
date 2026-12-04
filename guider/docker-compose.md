# Docker Compose

Med Compose beskriver du **alla** containrar, nätverk och volymer i en fil, `compose.yaml`, och styr allt med ett kommando.

```yaml
services:
  web:
    image: nginx:alpine           # en färdig image ...
    ports:
      - "9000:80"
    volumes:
      - ./html:/usr/share/nginx/html:ro
    depends_on:
      - api

  api:
    build: ./api                  # ... eller bygg från en Dockerfile

  db:
    image: postgres:17
    environment:
      POSTGRES_PASSWORD: hemligt
    volumes:
      - dbdata:/var/lib/postgresql/data

volumes:
  dbdata:
```

## Kommandon

Kör dem i mappen där `compose.yaml` ligger.

| Kommando | Gör |
|---|---|
| `docker compose up -d` | Skapa och starta allt i bakgrunden |
| `docker compose up -d --build` | Bygg om images först |
| `docker compose ps` / `ps -a` | Status |
| `docker compose logs -f TJÄNST` | Följ loggen |
| `docker compose exec TJÄNST sh` | Skal i en tjänst |
| `docker compose restart TJÄNST` | Starta om en tjänst |
| `docker compose stop` / `start` | Stoppa / starta, men behåll containrarna |
| `docker compose down` | Ta bort containrar och nätverk |
| `docker compose down -v` | ... och volymerna |
| `docker compose config` | Kontrollera filen och visa hur Docker tolkar den |
| `docker compose run --rm TJÄNST` | Kör en tjänst en gång, t.ex. ett verktyg |

## Nycklar under en tjänst

| Nyckel | Betyder |
|---|---|
| `image:` | Imagen som används |
| `build: ./mapp` | Bygg imagen från Dockerfile i mappen |
| `ports:` | Publicera portar, `"dator:container"`. Skriv med citattecken |
| `volumes:` | Bind mounts (`./mapp:/sökväg`) och volymer (`namn:/sökväg`) |
| `environment:` | Miljövariabler |
| `depends_on:` | Starta efter de här tjänsterna |
| `networks:` | Vilka nätverk tjänsten ligger i |
| `command:` | Byt ut imagens CMD |
| `restart: unless-stopped` | Starta om om den kraschar |
| `healthcheck:` | Ett test som Docker kör för att se att tjänsten mår bra |
| `mem_limit: 64m` / `cpus: "0.5"` | Gränser för minne och processor |
| `profiles: [namn]` | Startas bara när profilen väljs, t.ex. verktyg |

## Nätverket

Compose skapar ett nätverk för projektet, oftast `mappnamn_default`. Alla tjänster hamnar i det och når varandra
med **tjänstens namn**: `http://api/`, `http://chattserver:3000`. Läs mer i [Docker-nätverk](docker-natverk.md).

Containrarna får namn som `mappnamn-tjänst-1`. Se dem med `docker compose ps`.

## YAML

- Indrag med **mellanslag**, två per nivå. **Aldrig tabb.**
- `nyckel: värde`, och listor med `- `.
- Kommentarer börjar med `#`.
- Skriv portar inom citattecken: `"8080:80"`.

Det vanligaste felet är fel indrag. `docker compose config` säger vilken rad.

## include: dela upp i flera filer

```yaml
include:
  - ../14-prometheus/compose.yaml

services:
  grafana:
    image: grafana/grafana
```

Allt i den inkluderade filen blir en del av projektet, som om det stod i samma fil.

## healthcheck

```yaml
    healthcheck:
      test: ["CMD", "wget", "-qO-", "http://localhost/health"]
      interval: 10s
      timeout: 3s
      retries: 3
```

Docker kör kommandot var tionde sekund. Lyckas det står tjänsten som `healthy` i `docker compose ps`.

➡️ Övningar: [10 – Docker Compose](../10-docker-compose/), [11 – Chatten](../11-chatten/)
