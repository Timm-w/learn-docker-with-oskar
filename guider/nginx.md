# nginx

[nginx](https://nginx.org/) är en av världens vanligaste webbservrar. I kursen används den på två sätt:

1. **Webbserver**: visar filer (HTML, CSS, bilder) från en mapp.
2. **Reverse proxy**: tar emot förfrågningar och skickar dem vidare till ett annat program, t.ex. chattservern.

## Konfigurationen

I den officiella imagen ligger konfigurationen för webbplatsen i `/etc/nginx/conf.d/default.conf`.
Byt ut den med `COPY` i en Dockerfile eller med en bind mount.

```nginx
server {
    listen 80;                              # port inne i containern
    server_name localhost;
    root /usr/share/nginx/html;             # mappen med filerna
    index index.html;                       # filen som visas för /

    location / {                            # alla adresser som börjar med /
        try_files $uri $uri/ =404;          # filen, mappen, annars 404
    }
}
```

Varje rad slutar med `;`. Block står inom `{ }`.

## location

`location` väljer vad som händer med en viss adress. nginx väljer den bästa träffen.

| Skrivsätt | Matchar | Exempel |
|---|---|---|
| `location = /health` | Exakt den adressen | bara `/health` |
| `location /api/` | Allt som börjar med | `/api/`, `/api/users` |
| `location ~ \.png$` | Reguljärt uttryck | alla adresser som slutar med `.png` |

## Vanliga direktiv

| Direktiv | Gör |
|---|---|
| `return 200 "OK\n";` | Svara direkt med statuskod och text |
| `return 301 /ny;` | Skicka besökaren vidare |
| `default_type text/plain;` | Innehållstyp om nginx inte vet |
| `error_page 404 /404.html;` | Egen felsida |
| `add_header X-Namn "värde" always;` | Lägg till en header i svaret (`always` = även på fel) |
| `alias /mapp/;` | Hämta filer från en annan mapp än `root` för den här location |
| `stub_status;` | Visa nginx egna siffror (för övervakning) |
| `access_log off;` | Logga inte anropen hit |

## Reverse proxy

```nginx
location /api/ {
    proxy_pass http://api:80/;
}
```

nginx skickar förfrågan vidare till tjänsten `api` och skickar tillbaka svaret. Webbläsaren pratar bara med nginx.

**Snedstrecket sist i `proxy_pass` spelar roll:** med `http://api:80/` blir `/api/users` till `/users` hos api.
Utan snedstreck (`http://api:80`) skickas hela `/api/users` vidare.

### WebSocket genom nginx

```nginx
location /ws {
    proxy_pass http://chattserver:3000;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_read_timeout 3600s;
}
```

En WebSocket börjar med en begäran om att **byta protokoll** (se [Portar och protokoll](portar-och-protokoll.md#6-websocket)).
De headers som ber om bytet skickas inte vidare automatiskt, så de måste anges. `proxy_read_timeout` hindrar nginx från
att stänga anslutningar som är tysta en stund.

## Testa och ladda om

```powershell
docker exec NAMN nginx -t          # kontrollera konfigurationen
docker exec NAMN nginx -s reload   # läs in den igen utan omstart
```

Ett fel i konfigurationen gör att nginx inte startar, och containern stannar direkt. Läs `docker logs NAMN`:
felet står med filnamn och radnummer, t.ex. `unknown directive "listn" in /etc/nginx/conf.d/default.conf:2`.

## Loggar

nginx skriver en rad per anrop till `docker logs`:

```
172.18.0.1 - - [04/Dec/2026:12:00:00 +0000] "GET / HTTP/1.1" 200 615 "-" "curl/8.5.0"
```

avsändare, tid, förfrågan, statuskod, storlek, och vilket program som frågade.

➡️ Övningar: [08 – nginx-konfiguration](../08-nginx-config/), [10 – Docker Compose](../10-docker-compose/)
